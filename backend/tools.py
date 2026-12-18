"""Bounded agent tools. Read-only external access; write actions only return a confirmation proposal."""
import ast, base64, datetime as dt, html, ipaddress, json, math, operator, re, secrets, socket, string, urllib.error, urllib.parse, urllib.request, uuid
from html.parser import HTMLParser
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from backend.storage import env, require, now, mask, LOCAL_DEMO, rows, cache, digest

try:
    TZ = ZoneInfo('Asia/Shanghai')
except ZoneInfoNotFoundError:
    TZ = dt.timezone(dt.timedelta(hours=8))

_ZONE_OFFSETS = {'Asia/Shanghai': 8, 'Asia/Singapore': 8, 'Asia/Tokyo': 9, 'America/New_York': -5,
                 'Europe/London': 0, 'America/Los_Angeles': -8, 'Europe/Paris': 1, 'Australia/Sydney': 10,
                 'UTC': 0, 'Etc/UTC': 0}


def _zone(name):
    try:
        return ZoneInfo(name)
    except ZoneInfoNotFoundError:
        return dt.timezone(dt.timedelta(hours=_ZONE_OFFSETS.get(name, 8)))


class ToolError(Exception):
    pass


# ---------- response template ----------
def _md(text):
    return str(text).replace('\r', '').replace('\n', ' ').replace('[', '(').replace(']', ')')[:240]


def link(title, url):
    return '[' + _md(title) + '](' + url + ')'


def compose(answer, basis=None, extra=None, sources=None):
    out = '**答**：' + str(answer).strip()
    if basis:
        out += '\n\n**依据**：\n' + '\n'.join('- ' + str(x) for x in basis)
    if extra:
        out += '\n\n**补充**：\n' + '\n'.join('- ' + str(x) for x in extra)
    if sources:
        out += '\n\n**来源**：\n' + '\n'.join('- ' + str(x) for x in sources)
    return out


def _result(answer, basis=None, extra=None, sources=None, intent='', **kw):
    out = dict(answer=compose(answer, basis, extra, sources), intent=intent)
    if sources:out['sources']=sources
    out.update(kw)
    return out


# ---------- safe HTTP ----------
def _safe_url(url):
    try:
        if not isinstance(url,str) or len(url)>2048 or any(ord(x)<33 or x=='\\' for x in url):
            raise ValueError()
        parts=urllib.parse.urlsplit(url)
        if parts.scheme not in ('http','https') or not parts.hostname or parts.username is not None:
            raise ValueError()
        port=443 if parts.scheme=='https' else 80
        if parts.port is not None and parts.port!=port:raise ValueError()
        if any(k.lower() in ('token','password','api_key','key','secret','code','access_token','signature') for k,v in urllib.parse.parse_qsl(parts.query)):
            raise ValueError()
        infos=socket.getaddrinfo(parts.hostname,port,type=socket.SOCK_STREAM)
        addresses=[ipaddress.ip_address(item[4][0]) for item in infos]
    except (ValueError,OSError,UnicodeError):
        raise ToolError('链接格式无效或域名无法解析')
    if not addresses or any(not ip.is_global or ip.is_multicast or ip.is_reserved or getattr(ip,'ipv4_mapped',None) for ip in addresses):
        raise ToolError('仅支持公网网页')
    return parts,str(addresses[0]),port


def _http(url, payload=None, headers=None, timeout=8, maxbytes=400000, method=None, redirects=3):
    import http.client,ssl,time
    if env('TOOLS_OFFLINE')=='1':raise ToolError('当前为离线模式')
    end=time.monotonic()+min(timeout,10)
    for hop in range(redirects+1):
        parts,ip,port=_safe_url(url)
        if (headers or payload is not None) and parts.scheme!='https':
            raise ToolError('外部数据服务需要 HTTPS')
        remaining=end-time.monotonic()
        if remaining<=0:raise ToolError('请求超时')
        data=payload
        if payload is not None and not isinstance(payload,bytes):
            data=(payload if isinstance(payload,str) else json.dumps(payload)).encode()
        h={'User-Agent':'Meixue/1.0','Accept-Language':'zh-CN,zh;q=0.8,en;q=0.5',**(headers or {})}
        if data is not None:h.setdefault('Content-Type','application/json')
        # Connect to the validated address, verify the certificate against the original host.
        conn=http.client.HTTPConnection(parts.hostname,port,timeout=remaining)
        try:
            conn.sock=socket.create_connection((ip,port),timeout=remaining)
            if parts.scheme=='https':
                conn.sock=ssl.create_default_context().wrap_socket(conn.sock,server_hostname=parts.hostname)
            path=urllib.parse.quote(parts.path or '/',safe='/%:@-._~!$&()*+,;=')
            if parts.query:path+='?'+urllib.parse.quote(parts.query,safe="=&%:/?+,;@")
            conn.request(method or ('POST' if data is not None else 'GET'),path,data,h)
            with conn.getresponse() as response:
                if response.status in (301,302,303,307,308):
                    dest=response.getheader('Location')
                    if not dest or headers or data is not None or hop>=redirects:raise ToolError('无法安全跟随网页跳转')
                    url=urllib.parse.urljoin(url,dest)
                    if parts.scheme=='https' and not url.startswith('https://'):raise ToolError('不支持降级跳转')
                    continue
                if response.status!=200:raise ToolError('外部服务暂时不可用')
                content=response.getheader('content-type','')
                if not content.startswith(('text/','application/json','application/xml','application/xhtml','application/rss')):
                    raise ToolError('仅支持网页、文本和公开数据')
                buf=bytearray()
                while len(buf)<maxbytes:
                    if time.monotonic()>=end:raise ToolError('请求超时')
                    block=response.read1(min(maxbytes-len(buf),65536))
                    if not block:break
                    buf.extend(block)
                return url,content,buf.decode(response.headers.get_content_charset() or 'utf-8',errors='replace')
        except (OSError,http.client.HTTPException,UnicodeError,LookupError):
            raise ToolError('网络连接失败或超时')
        finally:conn.close()
    raise ToolError('跳转超限')


def _json(url, payload=None, headers=None, timeout=8, method=None):
    _, _, text = _http(url, payload, headers, timeout=timeout, method=method)
    try:
        return json.loads(text)
    except ValueError:
        raise ToolError('返回数据格式异常')


class _TextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.skip = 0
        self.in_title = False
        self.title = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in ('script', 'style', 'noscript', 'svg', 'template', 'iframe'):
            self.skip += 1
            return
        if tag == 'title':
            self.in_title = True
        if tag in ('p', 'div', 'br', 'li', 'h1', 'h2', 'h3', 'h4', 'tr', 'section', 'article', 'blockquote'):
            self.parts.append('\n')

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ('script', 'style', 'noscript', 'svg', 'template', 'iframe') and self.skip:
            self.skip -= 1
        if tag == 'title':
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title.append(data)
        if not self.skip:
            self.parts.append(data)

    def text(self):
        value = html.unescape(''.join(self.parts))
        value = re.sub(r'[ \t\f\v]+', ' ', value)
        value = re.sub(r'\n\s*\n+', '\n', value)
        return value.strip()


def _extract_text(page):
    parser = _TextParser()
    try:
        parser.feed(page)
        parser.close()
    except Exception:
        pass
    title = re.sub(r'\s+', ' ', ''.join(parser.title)).strip()
    return title, parser.text()


# ---------- local tools ----------
def _cached_json(key, loader, ttl=600):
    raw = cache.get(key)
    if raw:
        try:
            return json.loads(raw)
        except ValueError:
            pass
    value = loader()
    try:
        cache.setex(key, ttl, json.dumps(value, ensure_ascii=False))
    except Exception:
        pass
    return value


def tool_time(q):
    if not re.search(r'几点|现在.*(?:时间|日期|日期是)|今天.*(?:几号|几日|星期|周几|日期)|明天.*(?:几号|几日|星期|周几|日期)|星期几|周几|当前时间|现在时间', q):
        return None
    tzname = 'Asia/Shanghai'
    for k, v in [('东京', 'Asia/Tokyo'), ('纽约', 'America/New_York'), ('伦敦', 'Europe/London'), ('洛杉矶', 'America/Los_Angeles'),
                 ('巴黎', 'Europe/Paris'), ('悉尼', 'Australia/Sydney'), ('新加坡', 'Asia/Singapore'), ('北京', 'Asia/Shanghai'),
                 ('上海', 'Asia/Shanghai'), ('UTC', 'UTC'), ('格林尼治', 'UTC')]:
        if k in q:
            tzname = v
            break
    base = dt.datetime.now(_zone(tzname))
    offset = 1 if '明天' in q else 2 if '后天' in q else 0
    base = base + dt.timedelta(days=offset)
    week = '一二三四五六日'[base.weekday()]
    if offset:
        ans = ('明天' if offset == 1 else '后天') + '是 ' + base.strftime('%Y年%m月%d日') + ' 星期' + week + '（' + tzname + '）。'
    else:
        ans = base.strftime('%Y年%m月%d日') + ' 星期' + week + '，当前时间 ' + base.strftime('%H:%M:%S') + '（' + tzname + '）。'
    return _result(ans, intent='time')


_ALLOWED_BINOPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
                   ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow}
_ALLOWED_UNOPS = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_ALLOWED_FUNCS = {'abs': abs, 'round': round, 'min': min, 'max': max, 'sqrt': math.sqrt, 'sin': math.sin,
                  'cos': math.cos, 'tan': math.tan, 'log': math.log, 'log10': math.log10, 'exp': math.exp,
                  'floor': math.floor, 'ceil': math.ceil}
_ALLOWED_NAMES = {'pi': math.pi, 'e': math.e}


def safe_calc(expression):
    if not isinstance(expression, str) or not expression.strip() or len(expression) > 200:
        raise ValueError('算式为空或过长')
    try:
        tree = ast.parse(expression.replace('^', '**').replace('×', '*').replace('÷', '/').replace('（', '(').replace('）', ')'), mode='eval')
    except SyntaxError:
        raise ValueError('算式格式不正确')
    def walk(node):
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
            left, right = walk(node.left), walk(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 1000:
                raise ValueError('指数过大')
            if isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)) and right == 0:
                raise ValueError('除数不能为 0')
            value=_ALLOWED_BINOPS[type(node.op)](left,right)
            if type(value) is int and value.bit_length()>2048:raise ValueError('结果过大')
            if type(value) is not int and (type(value) is not float or not math.isfinite(value)):raise ValueError('结果超出范围')
            return value
        if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNOPS:
            return _ALLOWED_UNOPS[type(node.op)](walk(node.operand))
        if isinstance(node, ast.Name) and node.id in _ALLOWED_NAMES:
            return _ALLOWED_NAMES[node.id]
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _ALLOWED_FUNCS and not node.keywords:
            args = [walk(a) for a in node.args]
            if len(args) > 4:
                raise ValueError('参数过多')
            return _ALLOWED_FUNCS[node.func.id](*args)
        raise ValueError('包含不支持的运算符')
    value = walk(tree)
    if isinstance(value, complex) or abs(value)>1e18 or not math.isfinite(value):
        raise ValueError('结果超出范围')
    return value


def tool_calculate(q):
    if not re.search(r'计算|算一下|算算|等于多少|百分之多少|结果是多少|求值', q) and not re.search(r'[0-9]\s*[+\-*/^×÷]\s*[0-9]', q):
        return None
    if re.search(r'\d{4}-\d{1,2}-\d{1,2}', q):
        return None
    expr=re.sub(r'^(?:请|帮我|请帮我)?(?:计算一下|计算|算一下|算算|求值)\s*[：:]?\s*','',q.strip())
    expr=re.sub(r'(?:等于多少|结果是多少|是多少|=)?[?？。 ]*$','',expr)
    if not re.fullmatch(r'[\d\s.+\-*/^%×÷()（）]+',expr):return None
    try:
        value = safe_calc(expr)
    except Exception as exc:
        return _result('算式无法计算：' + str(exc) + '。请使用数字与 + - * / ( ) 等基本运算符。', intent='calculate')
    if isinstance(value, float) and abs(value - round(value)) < 1e-9:
        value = int(round(value))
    elif isinstance(value, float):
        value = round(value, 8)
    ans = expr.replace(' ', '') + ' = ' + str(value)
    return _result(ans, extra=['仅做本地数值计算，不连接外部服务。'], intent='calculate')


UNITS = {
    'mm': ('length', 0.001, '毫米'), '毫米': ('length', 0.001, '毫米'), 'cm': ('length', 0.01, '厘米'), '厘米': ('length', 0.01, '厘米'),
    'm': ('length', 1.0, '米'), '米': ('length', 1.0, '米'), 'km': ('length', 1000.0, '千米'), '千米': ('length', 1000.0, '千米'),
    '公里': ('length', 1000.0, '公里'), 'mi': ('length', 1609.344, '英里'), '英里': ('length', 1609.344, '英里'),
    'ft': ('length', 0.3048, '英尺'), '英尺': ('length', 0.3048, '英尺'), 'in': ('length', 0.0254, '英寸'), '英寸': ('length', 0.0254, '英寸'),
    'yd': ('length', 0.9144, '码'), '码': ('length', 0.9144, '码'),
    'kg': ('weight', 1.0, '千克'), '千克': ('weight', 1.0, '千克'), '公斤': ('weight', 1.0, '公斤'), 'g': ('weight', 0.001, '克'),
    '克': ('weight', 0.001, '克'), 'mg': ('weight', 1e-6, '毫克'), '毫克': ('weight', 1e-6, '毫克'), 't': ('weight', 1000.0, '吨'),
    '吨': ('weight', 1000.0, '吨'), 'lb': ('weight', 0.45359237, '磅'), '磅': ('weight', 0.45359237, '磅'),
    'oz': ('weight', 0.028349523125, '盎司'), '盎司': ('weight', 0.028349523125, '盎司'),
    'c': ('temp', None, '摄氏度'), '℃': ('temp', None, '摄氏度'), '摄氏度': ('temp', None, '摄氏度'),
    'f': ('temp', None, '华氏度'), '℉': ('temp', None, '华氏度'), '华氏度': ('temp', None, '华氏度'),
    'k': ('temp', None, '开尔文'), '开尔文': ('temp', None, '开尔文'),
}


def _unit(name):
    raw = str(name).strip().lower().replace('度', '') if str(name).strip().lower() not in ('摄氏度', '华氏度', '长度') else str(name).strip().lower()
    raw = re.sub(r'[？?。！!，,；;]+$', '', raw).strip()
    return UNITS.get(raw), raw


def tool_units(q):
    if not re.search(r'换算|转换|等于|是多少|转为|多少| to ', q):
        return None
    m = re.search(r'(-?\d+(?:\.\d+)?)\s*([A-Za-z\u4e00-\u9fff℃℉°]+?)\s*(?:换算成|转换成|换算为|换算|转为|等于|是|到|to|in)(?:多少)?\s*([A-Za-z\u4e00-\u9fff℃℉°]+)', q, re.I)
    if not m:
        return None
    num, a, b = float(m.group(1)), m.group(2), m.group(3)
    if re.search(r'美元|人民币|欧元|日元|英镑|港币|汇率|元|CNY|USD|EUR|JPY|GBP|HKD', a + b, re.I):
        return None
    ua, _ = _unit(a)
    ub, _ = _unit(b)
    if not ua or not ub:
        return None
    if ua[0] != ub[0]:
        return _result('这两个单位不属于同一类别（' + ua[2] + ' 和 ' + ub[2] + '），无法直接换算。', intent='unit')
    if ua[0] == 'temp':
        def c(v, n):
            n = _unit(n)[1]
            if n in ('c', '℃', '摄氏度'):
                return v
            if n in ('f', '℉', '华氏度'):
                return (v - 32) * 5 / 9
            return v - 273.15
        def out(cv, n):
            n = _unit(n)[1]
            if n in ('c', '℃', '摄氏度'):
                return cv
            if n in ('f', '℉', '华氏度'):
                return cv * 9 / 5 + 32
            return cv + 273.15
        result = out(c(num, a), b)
    else:
        result = num * ua[1] / ub[1]
    return _result(str(m.group(1)) + ' ' + ua[2] + ' = ' + ('%.6g' % result) + ' ' + ub[2] + '。', intent='unit')


CURRENCIES = [('人民币', 'CNY'), ('人民币', 'CNY'), ('rmb', 'CNY'), ('cny', 'CNY'), ('美元', 'USD'), ('美金', 'USD'), ('usd', 'USD'),
              ('欧元', 'EUR'), ('eur', 'EUR'), ('日元', 'JPY'), ('jpy', 'JPY'), ('英镑', 'GBP'), ('gbp', 'GBP'), ('港币', 'HKD'),
              ('港元', 'HKD'), ('hkd', 'HKD'), ('新加坡元', 'SGD'), ('新元', 'SGD'), ('sgd', 'SGD'), ('澳元', 'AUD'), ('aud', 'AUD'),
              ('加元', 'CAD'), ('cad', 'CAD'), ('韩元', 'KRW'), ('krw', 'KRW'), ('瑞士法郎', 'CHF'), ('chf', 'CHF'), ('泰铢', 'THB'),
              ('thb', 'THB'), ('元', 'CNY')]


def _find_currencies(q):
    hits = []
    taken = set()
    for word, code in CURRENCIES:
        for m in re.finditer(re.escape(word), q, re.I):
            if any(i in taken for i in range(m.start(), m.end())):
                continue
            hits.append((m.start(), code, word))
            taken.update(range(m.start(), m.end()))
    hits.sort()
    seen = []
    for pos, code, word in hits:
        if not seen or seen[-1][1] != code:
            seen.append((pos, code, word))
    return seen


def tool_currency(q):
    if not re.search(r'汇率|兑换|换汇|等于多少.*(?:元|美元|欧元|日元|英镑|港币)|多少(?:人民币|美元|欧元|日元|英镑|港币)', q):
        return None
    cur = _find_currencies(q)
    if not cur:
        return None
    base = cur[0][1]
    target = cur[1][1] if len(cur) > 1 else ('USD' if base == 'CNY' else 'CNY')
    if base == target:
        return _result('同一货币无需换算。', intent='currency')
    m = re.search(r'(\d+(?:\.\d+)?)', q)
    amount = float(m.group(1)) if m else 1.0
    try:
        data = _cached_json('tool:fx:' + base + ':' + target, lambda: _json('https://api.frankfurter.app/latest?from=' + base + '&to=' + target), 1800)
        rate = float(data['rates'][target])
        date = data.get('date', '')
    except Exception:
        return _result('汇率服务暂时不可用，请稍后重试或通过银行公布牌价核对。', intent='currency')
    ans = ('%g' % amount) + ' ' + base + ' ≈ ' + ('%.2f' % (amount * rate)) + ' ' + target + '（参考汇率 1 ' + base + ' = ' + ('%.4f' % rate) + ' ' + target + (('，日期 ' + date) if date else '') + '）。'
    return _result(ans, basis=['汇率为公开市场参考价，未含手续费和买卖点差。'],
                   extra=['实际结汇/购汇金额以银行或支付机构成交价为准。'],
                   sources=[link('Frankfurter 汇率数据', 'https://api.frankfurter.app/latest?from=' + base + '&to=' + target)],
                   intent='currency')


WEATHER_CODES = {0: '晴', 1: '大致晴朗', 2: '多云', 3: '阴', 45: '有雾', 48: '雾凇', 51: '小毛毛雨', 53: '毛毛雨', 55: '大毛毛雨',
                 56: '冻毛毛雨', 57: '强冻毛毛雨', 61: '小雨', 63: '中雨', 65: '大雨', 66: '冻雨', 67: '强冻雨', 71: '小雪', 73: '中雪',
                 75: '大雪', 77: '雪粒', 80: '小阵雨', 81: '阵雨', 82: '强阵雨', 85: '小阵雪', 86: '大阵雪', 95: '雷暴', 96: '雷暴伴小冰雹', 99: '雷暴伴大冰雹'}


def _weather_code(code):
    return WEATHER_CODES.get(code, '天气状况未知')


def _geocode(city, count=1):
    url = 'https://geocoding-api.open-meteo.com/v1/search?name=' + urllib.parse.quote(city) + '&count=' + str(count) + '&language=zh&format=json'
    data = _json(url, timeout=8)
    return data.get('results') or []


def _city_in_text(q):
    city = ''
    m = re.search(r'([\u4e00-\u9fffA-Za-z·]{2,12}?)(?:今天|明天|后天|现在)?的?(?:天气|气温|温度|下雨|降雨|降雨概率|冷不冷|热不热)', q)
    if m:
        city = m.group(1)
    if not city:
        m = re.search(r'(?:查询|查一下|看看|请问)?\s*(?:天气|气温|温度)\s*(?:怎么样|如何|情况)?[，,：: ]*([\u4e00-\u9fffA-Za-z·]{2,12})', q)
        if m:
            city = m.group(1)
    city = re.sub(r'^(?:请|帮我|查一下|查查|查询|看看|请问|今天|明天|现在|这边|那里)+', '', city)
    city = re.sub(r'(?:的|那里|这边|今天|明天|现在)$', '', city)
    return city.strip('，,。？?！! ')


def tool_weather(q):
    if not re.search(r'天气|气温|温度|下雨|降雨|冷不冷|热不热|刮风', q):
        return None
    city = _city_in_text(q)
    if city in ('如何','怎么样','预报','怎样','当地','这里','我这边'):city=''
    if not city:
        return _result('请告诉我想查询的城市，例如“北京今天天气”。', intent='weather')
    try:
        def load():
            places = _geocode(city)
            if not places:
                raise ToolError('没有找到该城市')
            p = places[0]
            url = ('https://api.open-meteo.com/v1/forecast?latitude=' + str(p['latitude']) + '&longitude=' + str(p['longitude']) +
                   '&current=temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m' +
                   '&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code&timezone=auto&forecast_days=3')
            w = _json(url, timeout=8)
            return {'place': {'name': p.get('name', city), 'admin1': p.get('admin1', ''), 'country': p.get('country', '')}, 'weather': w}
        data = _cached_json('tool:weather:' + digest(city), load, 600)
    except Exception as exc:
        return _result('天气查询暂时不可用（' + (str(exc) if isinstance(exc, ToolError) else '服务异常') + '），请稍后重试。', intent='weather')
    place, w = data['place'], data['weather']
    current = w.get('current', {})
    daily = w.get('daily', {})
    days = daily.get('time', [])
    lo = daily.get('temperature_2m_min', [])
    hi = daily.get('temperature_2m_max', [])
    rain = daily.get('precipitation_probability_max', [])
    codes = daily.get('weather_code', [])
    name = ' '.join(x for x in [place.get('name', city), place.get('admin1', ''), place.get('country', '')] if x)
    temp = current.get('temperature_2m')
    ans = name + '今天' + _weather_code(codes[0] if codes else current.get('weather_code')) + '，气温 ' + str(lo[0] if lo else '?') + '~' + str(hi[0] if hi else '?') + '°C'
    if rain and rain[0] is not None:
        ans += '，降水概率 ' + str(rain[0]) + '%'
    if temp is not None:
        ans += '；当前约 ' + str(temp) + '°C'
    ans += '。'
    basis = []
    names = ['今天', '明天', '后天']
    limit=min(3,len(days),len(lo),len(hi),len(codes))
    if not limit:return _result('天气数据不完整，请稍后重试。',intent='weather')
    for i in range(1,limit):
        basis.append(names[i] + '：' + _weather_code(codes[i] if i < len(codes) else '') + '，' + str(lo[i] if i < len(lo) else '?') + '~' + str(hi[i] if i < len(hi) else '?') + '°C' + (('，降水概率 ' + str(rain[i]) + '%') if i < len(rain) and rain[i] is not None else ''))
    offset=2 if '后天' in q else 1 if '明天' in q else 0
    if offset:
        if offset>=limit:return _result('暂无指定日期的预报。',intent='weather')
        basis[offset-1],ans=ans,name+' '+basis[offset-1]
    return _result(ans, basis=basis or None, extra=['天气数据来自开源预报，临近出门请留意更新。'],
                   sources=[link('Open-Meteo 天气预报', 'https://open-meteo.com/en/docs')], intent='weather')


def tool_geo(q):
    if not re.search(r'我在哪|我的位置|我的坐标|经纬度|定位|所在城市', q):
        return None
    city = ''
    m = re.search(r'(?:在|查|位于)\s*([\u4e00-\u9fffA-Za-z·]{2,12})\s*(?:的)?(?:位置|坐标|经纬度)', q)
    if m:
        city = m.group(1)
    try:
        if city:
            places = _geocode(city)
            if not places:
                raise ToolError('没有找到该地点')
            p = places[0]
            ans = p.get('name', city) + '（' + ' '.join(x for x in [p.get('admin1', ''), p.get('country', '')] if x) + '）位于纬度 ' + ('%.4f' % p['latitude']) + '、经度 ' + ('%.4f' % p['longitude']) + '。'
            source = link('Open-Meteo 地理编码', 'https://open-meteo.com/en/docs/geocoding-api')
        else:
            return _result('请点击输入框上方的「定位」，同意后只在本机显示坐标。',intent='geo')
    except Exception as exc:
        return _result('位置查询暂时不可用（' + (str(exc) if isinstance(exc, ToolError) else '服务异常') + '）。', intent='geo')
    return _result(ans, basis=['定位结果为估算值，不能用于精确导航或追踪。'], sources=[source], intent='geo')


def tool_ip(q):
    if not re.search(r'我的\s*IP|IP\s*地址|IP\s*归属|公网\s*IP|查\s*IP', q, re.I):
        return None
    return _result('服务端网络出口无法代表你的设备。查看公网 IP 请自行打开查询页，网站将收到你的网络地址。',sources=[link('查看本机网络出口','https://ipinfo.io/')],intent='ip')


def tool_wiki(q):
    m = re.search(r'(?:维基百科|维基|Wikipedia)\s*(?:查一下|查询|搜索|介绍|中的|里的|上)?\s*[：: ]?\s*(.+)', q, re.I)
    term = ''
    if m:
        term = re.sub(r'(?:是什么|是谁|的介绍|词条|吧|？|\?|。)+$', '', m.group(1)).strip()
    if not term:
        return None
    term = term[:60]
    data = None
    lang = 'zh'
    try:
        data = _json('https://zh.wikipedia.org/api/rest_v1/page/summary/' + urllib.parse.quote(term), timeout=8)
    except Exception:
        try:
            data = _json('https://en.wikipedia.org/api/rest_v1/page/summary/' + urllib.parse.quote(term), timeout=8)
            lang = 'en'
        except Exception:
            data = None
    if not data or not data.get('extract'):
        return _result('维基百科没有返回“' + term + '”的摘要，可以换个名称试试。', intent='wiki')
    page = ((data.get('content_urls') or {}).get('desktop') or {}).get('page') or (('https://' + lang + '.wikipedia.org/wiki/' + urllib.parse.quote(term)))
    ans = data.get('extract', '')[:420]
    title = data.get('title', term)
    return _result(ans, extra=['摘要来自维基百科，词条内容可能随时间更新。'],
                   sources=[link(title + ' · 维基百科', page)], intent='wiki')


def tool_dictionary(q):
    if not re.search(r'词典|单词|音标|释义|英文单词|什么意思|怎么读|英文怎么说', q):
        return None
    if not re.search(r'词典|单词|音标|释义|英文单词', q):
        # only treat as dictionary when a single English word is being asked
        tokens = re.findall(r'[A-Za-z][A-Za-z\'-]{1,30}', q)
        if len(tokens) != 1:
            return None
    m = re.search(r'(?:单词|词典|音标|释义|英文|英语单词)\s*[：: ]?\s*([A-Za-z][A-Za-z\'-]{1,30})', q)
    if not m:
        tokens = re.findall(r'[A-Za-z][A-Za-z\'-]{1,30}', q)
        word = tokens[-1] if tokens else ''
    else:
        word = m.group(1)
    if not word:
        return None
    try:
        data = _json('https://api.dictionaryapi.dev/api/v2/entries/en/' + urllib.parse.quote(word), timeout=8)
        entry = data[0]
    except Exception:
        return _result('没有查到英文单词“' + word + '”的词典释义。', intent='dictionary')
    phonetic = entry.get('phonetic') or next((p.get('text', '') for p in entry.get('phonetics', []) if p.get('text')), '')
    meanings = entry.get('meanings') or []
    ans = word + ((' /' + phonetic + '/') if phonetic else '')
    basis = []
    for mean in meanings[:2]:
        pos = mean.get('partOfSpeech', '')
        for d in (mean.get('definitions') or [])[:2]:
            example = ('，例：' + d['example']) if d.get('example') else ''
            basis.append((pos + '：' if pos else '') + d.get('definition', '') + example)
    if not basis:
        return _result('词典返回了“' + word + '”的条目，但没有释义。', intent='dictionary')
    return _result(ans, basis=[x[:140] for x in basis], sources=[link('Free Dictionary: ' + word, 'https://api.dictionaryapi.dev/api/v2/entries/en/' + urllib.parse.quote(word))], intent='dictionary')


def tool_translate(q):
    if not re.search(r'翻译|译成|译为|英文怎么说|中文怎么说|英语怎么说|用英语|用英文|用日语', q):
        return None
    target = 'en'
    if re.search(r'(?:中文|汉语|Chinese|用中文)', q, re.I):
        target = 'zh-CN'
    if re.search(r'(?:日文|日语|Japanese|用日语)', q, re.I):
        target = 'ja'
    if re.search(r'(?:法文|法语|French)', q, re.I):
        target = 'fr'
    if re.search(r'(?:德文|德语|German)', q, re.I):
        target = 'de'
    body = ''
    m = re.search(r'(?:请)?(?:帮我)?(?:翻译|译成|译为|把)\s*[：:]?\s*(.+)', q)
    if m:
        body = m.group(1)
    if not body:
        m = re.search(r'(.+?)\s*(?:用)?(?:英文|英语|中文|汉语|日文|日语|法文|法语|德文|德语|English|Chinese|Japanese|French|German)\s*(?:怎么说|怎么表达|是什么)', q, re.I)
        if m:
            body = m.group(1)
    if not body:
        return _result('请把要翻译的内容一起发给我，例如“翻译成英文：今天天气很好”。', intent='translate')
    body = re.sub(r'^(?:以下|下面|这句|这个|这段)?(?:话|句子|文字)?(?:翻译)?(?:成|为|到)?(?:英文|英语|中文|汉语|日文|日语|法文|法语|德文|德语|English|Chinese|Japanese|French|German)\s*[：:，,]?\s*', '', body, flags=re.I)
    body = re.sub(r'(?:翻译)?(?:成|为|到)\s*(?:英文|英语|中文|汉语|日文|日语|法文|法语|德文|德语|English|Chinese|Japanese|French|German).*$', '', body, flags=re.I)
    body = body.strip(' ：:，,。？?')
    if not body:
        return _result('请把要翻译的内容一起发给我，例如“翻译成英文：今天天气很好”。', intent='translate')
    if re.search(r'[\u4e00-\u9fff]', body) and not re.search(r'(?:英文|英语|English)', q, re.I):
        target = 'en'
    if target == 'zh-CN':
        src = 'en'
    else:
        src = 'zh-CN' if re.search(r'[\u4e00-\u9fff]', body) else 'en'
    if src == target:
        target = 'en' if src == 'zh-CN' else 'zh-CN'
    if env('LIBRETRANSLATE_URL'):
        try:
            payload=dict(q=body[:300],source=src.split('-')[0],target=target.split('-')[0],format='text')
            if env('LIBRETRANSLATE_KEY'):payload['api_key']=env('LIBRETRANSLATE_KEY')
            value=_json(env('LIBRETRANSLATE_URL'),payload)['translatedText']
            return _result(value[:600],sources=[link('LibreTranslate','https://libretranslate.com/')],intent='translate')
        except Exception:return _result('配置的翻译服务暂时不可用。',intent='translate')
    try:
        data = _json('https://api.mymemory.translated.net/get?q=' + urllib.parse.quote(body[:300]) + '&langpair=' + urllib.parse.quote(src + '|' + target), timeout=10)
        translated = ((data.get('responseData') or {}).get('translatedText') or '').strip()
    except Exception:
        translated = ''
    if not translated:
        return _result('翻译服务暂时不可用，请稍后重试。', intent='translate')
    url = 'https://api.mymemory.translated.net/get?q=' + urllib.parse.quote(body[:300]) + '&langpair=' + urllib.parse.quote(src + '|' + target)
    return _result(translated[:600], basis=['原语言：' + src + '；目标语言：' + target + '；机器翻译仅供参考。'],
                   sources=[link('MyMemory 翻译', 'https://mymemory.translated.net/')], intent='translate')


def _parse_reminder_due(q, base=None):
    base = base or dt.datetime.now(TZ).replace(tzinfo=None, second=0, microsecond=0)
    relative=re.search(r'(\d+)\s*(分钟|分|小时|钟头)(?:后|之后)',q)
    if relative:
        minutes=int(relative[1])*(1 if relative[2] in ('分钟','分') else 60)
        return base+dt.timedelta(minutes=minutes) if 0<minutes<=525600 else None
    day_offset = 1 if '明天' in q else 2 if '后天' in q else 0
    when = re.search(r'(今天|明天|后天)?\s*(上午|早上|中午|下午|傍晚|晚上)?\s*(\d{1,2})\s*(?:[:：]|点|时)\s*(半|\d{1,2})?\s*(?:分)?', q)
    if when and ('提醒' in q or '闹钟' in q or '叫我' in q):
        d = day_offset
        phase = when.group(2) or ''
        hour = int(when.group(3))
        minute = 30 if when.group(4) == '半' else int(when.group(4) or 0)
        if phase in ('下午', '傍晚', '晚上') and hour < 12:
            hour += 12
        if phase == '中午' and hour < 11:
            hour += 12
        if 0 <= hour < 24 and 0 <= minute < 60:
            due = base + dt.timedelta(days=d)
            due = due.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if due <= base:
                due += dt.timedelta(days=1)
            return due
    m = re.search(r'(\d+)\s*(分钟|分|小时|钟头)(?:后|之后)', q)
    if m:
        n = int(m.group(1))
        return base + dt.timedelta(minutes=n if m.group(2) in ('分钟', '分') else n * 60)
    return None


def tool_reminder(c, u, r, q):
    if not re.search(r'提醒我|定个?闹钟|设个?闹钟|设个?提醒|叫我|别让我忘|倒计时', q):
        return None
    if r == 'guest':
        return _result('登录后可设置站内提醒。', intent='reminder')
    try:due = _parse_reminder_due(q)
    except (ValueError,OverflowError):due=None
    if due and (due.year>2099 or due.replace(second=0,microsecond=0)<=now().replace(second=0,microsecond=0)):due=None
    if not due:
        return _result('请告诉我具体时间，例如“10 分钟后提醒我喝水”或“明天早上 8 点叫我起床”。', intent='reminder')
    title = re.sub(r'^(?:请|帮我)?(?:设置?一个?|定个?|设定)?(?:提醒|闹钟|倒计时)?[：:，, ]*', '', q)
    title = re.sub(r'(?:提醒我|叫我|别让我忘|定个?闹钟|设个?闹钟|设个?提醒|倒计时)', '', title)
    title = re.sub(r'(?:今天|明天|后天)?\s*(?:上午|早上|中午|下午|傍晚|晚上)?\s*\d{1,2}\s*(?:[:：]|点|时)\s*(?:半|\d{1,2})?\s*(?:分)?(?:后|之后)?', '', title)
    title = re.sub(r'\d+\s*(?:分钟|分|小时|钟头)(?:后|之后)?', '', title)
    title = title.strip(' ，,。：:！!')
    if not title:
        title = '提醒事项'
    title = mask(title)[:80]
    proposal = dict(op='custom_reminder', id='', title=title, due=due.strftime('%Y-%m-%d'), time=due.strftime('%H:%M'),
                    owner=u, summary=title + ' · ' + due.strftime('%Y-%m-%d %H:%M'), status='待办')
    return _result('好的，我已准备好提醒“' + title + '”（' + due.strftime('%Y-%m-%d %H:%M') + '），请点击“核对并处理”确认创建。',
                   basis=['写入类操作需要你确认后才会执行。'], proposal=proposal, intent='reminder')


def tool_news(q):
    if not re.search(r'新闻|今日要闻|热点新闻|最新消息|头条', q):
        return None
    try:
        _, _, text = _http('https://news.google.com/rss?hl=zh-CN&gl=CN&ceid=CN:zh-Hans', timeout=8)
        import xml.etree.ElementTree as ET
        root = ET.fromstring(text)
        items = root.findall('.//item')[:5]
        if not items:
            raise ToolError('没有新闻条目')
        news = []
        for item in items:
            title = (item.findtext('title') or '').strip()
            link_url = (item.findtext('link') or '').strip()
            pub = (item.findtext('pubDate') or '').strip()
            if title and link_url:
                news.append((title, link_url, pub))
        if not news:
            raise ToolError('没有新闻条目')
    except Exception:
        return _result('新闻服务暂时不可用，请稍后重试。', intent='news')
    basis = [title + (('（' + pub[5:16] + '）') if pub else '') for title, link_url, pub in news]
    sources = [link(title, link_url) for title, link_url, pub in news]
    return _result('已获取当前中文新闻要点，以下为前 ' + str(len(news)) + ' 条。', basis=basis, sources=sources, intent='news')


FIN_SYMBOLS = {'特斯拉': 'TSLA', '英伟达': 'NVDA', '微软': 'MSFT', '苹果': 'AAPL', '谷歌': 'GOOGL', '亚马逊': 'AMZN', '比特币': 'BTC-USD',
               '以太坊': 'ETH-USD', '黄金': 'GC=F', '原油': 'CL=F', '纳斯达克指数': '^IXIC', '纳斯达克': '^IXIC', '标普500': '^GSPC',
               '道琼斯': '^DJI', '恒生指数': '^HSI', '上证指数': '000001.SS', '沪深300': '000300.SS', '腾讯': '0700.HK', '阿里巴巴': 'BABA'}


def tool_finance(q):
    if not re.search(r'股价|股票|基金|行情|指数|涨跌|比特币|币价|汇率走势', q):
        return None
    symbol = ''
    for name in sorted(FIN_SYMBOLS, key=len, reverse=True):
        if name in q:
            symbol = FIN_SYMBOLS[name]
            break
    if not symbol:
        m = re.search(r'(?:股票|基金|股价|行情|指数)\s*[：: ]?\s*([A-Za-z0-9.^=-]{1,12})', q)
        if m:
            symbol = m.group(1).upper()
    if not symbol:
        m = re.search(r'\b([A-Z]{1,5})\b', q)
        if m and m.group(1) not in ('AI', 'API', 'IP', 'USD', 'CNY', 'ETF', 'APP'):
            symbol = m.group(1)
    if not symbol:
        return _result('请告诉我想查询的股票、指数或加密货币代码，例如“苹果股价”或“AAPL”。', intent='finance')
    try:
        data = _json('https://query1.finance.yahoo.com/v8/finance/chart/' + urllib.parse.quote(symbol) + '?range=1d&interval=1d', timeout=8)
        meta = data['chart']['result'][0]['meta']
        price = meta.get('regularMarketPrice')
        prev = meta.get('chartPreviousClose') or meta.get('previousClose')
        currency = meta.get('currency', '')
        name = meta.get('shortName') or meta.get('symbol') or symbol
    except Exception:
        return _result('行情服务暂时不可用，或没有查到代码 ' + symbol + ' 的数据。', intent='finance')
    if price is None:
        return _result('没有查到 ' + symbol + ' 的最新价格。', intent='finance')
    chg = ((price - prev) / prev * 100) if prev else None
    ans = name + '（' + symbol + '）最新价 ' + ('%.4g' % price) + ' ' + currency + (('，较前收 ' + ('%+.2f' % chg) + '%') if chg is not None else '') + '。'
    return _result(ans, basis=['行情数据为延迟/公开参考数据，不构成投资建议。'],
                   sources=[link('Yahoo Finance: ' + symbol, 'https://finance.yahoo.com/quote/' + urllib.parse.quote(symbol))], intent='finance')


def tool_maps(q):
    if not re.search(r'多远|距离|路程|怎么走|路线', q):
        return None
    m = re.search(r'从\s*([\u4e00-\u9fffA-Za-z·]{2,16})\s*到\s*([\u4e00-\u9fffA-Za-z·]{2,16})', q)
    if not m:
        m = re.search(r'([\u4e00-\u9fffA-Za-z·]{2,16})\s*(?:到|去|至)\s*([\u4e00-\u9fffA-Za-z·]{2,16})\s*(?:多远|距离|路程|怎么走)', q)
    if not m:
        return None
    a, b = m.group(1).strip(), m.group(2).strip()
    try:
        pa, pb = _geocode(a), _geocode(b)
        if not pa or not pb:
            raise ToolError('没有找到其中一个地点')
        la1, lo1, la2, lo2 = pa[0]['latitude'], pa[0]['longitude'], pb[0]['latitude'], pb[0]['longitude']
        distance = None
        duration = None
        try:
            route = _json('https://router.project-osrm.org/route/v1/driving/' + str(lo1) + ',' + str(la1) + ';' + str(lo2) + ',' + str(la2) + '?overview=false', timeout=10)
            if route.get('routes'):
                distance = route['routes'][0]['distance']
                duration = route['routes'][0]['duration']
        except Exception:
            pass
        if distance is None:
            r1, r2 = math.radians(la1), math.radians(la2)
            dlat, dlon = r2 - r1, math.radians(lo2 - lo1)
            hav = math.sin(dlat / 2) ** 2 + math.cos(r1) * math.cos(r2) * math.sin(dlon / 2) ** 2
            distance = 6371000 * 2 * math.asin(math.sqrt(hav))
            basis = ['未能取得路网路线，结果为两点间直线距离。']
            ans = a + ' 到 ' + b + ' 的直线距离约 ' + ('%.1f' % (distance / 1000)) + ' 公里。'
        else:
            basis = ['按公开路网估算驾车距离和时长，实际受路况、路线与交通方式影响。']
            ans = a + ' 到 ' + b + ' 驾车约 ' + ('%.1f' % (distance / 1000)) + ' 公里' + (('，预计约 ' + str(max(1, round(duration / 60))) + ' 分钟') if duration else '') + '。'
        mapurl = 'https://www.openstreetmap.org/directions?engine=fossgis_osrm_car&route=' + str(lo1) + ',' + str(la1) + ';' + str(lo2) + ',' + str(la2)
        return _result(ans, basis=basis, extra=['未提供出发时间时，时长按当前路况估算。'], sources=[link('OpenStreetMap 路线', mapurl)], intent='maps')
    except ToolError as exc:
        return _result('路线查询失败：' + str(exc) + '。', intent='maps')
    except Exception:
        return _result('路线查询暂时不可用，请稍后重试。', intent='maps')


def tool_holiday(q):
    if not re.search(r'节假日|法定假期|放假安排|公共假期|假期', q):
        return None
    year = dt.date.today().year
    m = re.search(r'(20\d{2})\s*年', q)
    if m:
        year = int(m.group(1))
    cc, country = 'CN', '中国'
    for word, code, name in [('美国', 'US', '美国'), ('英国', 'GB', '英国'), ('日本', 'JP', '日本'), ('德国', 'DE', '德国'),
                             ('法国', 'FR', '法国'), ('新加坡', 'SG', '新加坡'), ('澳大利亚', 'AU', '澳大利亚')]:
        if word in q:
            cc, country = code, name
            break
    try:
        data = _json('https://date.nager.at/api/v3/PublicHolidays/' + str(year) + '/' + cc, timeout=8)
        items = sorted(data, key=lambda x: x.get('date', ''))
        today = dt.date.today().isoformat()
        upcoming = [x for x in items if x.get('date', '') >= today] if year == dt.date.today().year else items
        show = (upcoming or items)[:8]
        if not show:
            raise ToolError('没有查到假期记录')
        basis = []
        for x in show:
            try:
                wd = '星期' + '一二三四五六日'[dt.date.fromisoformat(x['date']).weekday()]
            except Exception:
                wd = ''
            basis.append(x.get('date', '') + ' ' + (x.get('localName') or x.get('name') or '') + (('（' + wd + '）') if wd else ''))
        ans = str(year) + ' 年' + country + '接下来共有 ' + str(len(upcoming or items)) + ' 个公共假期，以下列出最近的 ' + str(len(show)) + ' 个。'
    except Exception:
        return _result('节假日数据暂时不可用，请稍后重试或以当地官方公告为准。', intent='holiday')
    return _result(ans, basis=basis, extra=['公共假期来源不含调休、补班等地方安排，请以当地官方公告为准。'],
                   sources=[link('Nager.Date 公共假期: ' + country, 'https://date.nager.at/PublicHolidays/' + cc + '/' + str(year))], intent='holiday')


def tool_random(q):
    if re.search(r'随机密码|生成密码|随机数|uuid|UUID', q):
        if re.search(r'uuid|UUID', q):
            return _result(str(uuid.uuid4()), extra=['UUID 由本地安全随机源生成。'], intent='random')
        if re.search(r'随机数|随机整数', q):
            m = re.search(r'(\d+)\s*(?:到|至|-|~)\s*(\d+)', q)
            if m:
                lo, hi = sorted((int(m.group(1)), int(m.group(2))))
                if hi - lo > 1000000000:
                    return _result('随机数范围过大，请缩小到 10 亿以内。', intent='random')
                return _result(str(secrets.randbelow(hi - lo + 1) + lo), extra=['范围：' + str(lo) + ' 到 ' + str(hi) + '（含两端）。'], intent='random')
            return _result(str(secrets.randbelow(100) + 1), extra=['未指定范围，默认生成 1–100 的随机整数。'], intent='random')
        m = re.search(r'(\d+)\s*位', q)
        length = int(m.group(1)) if m else 16
        if length < 8 or length > 128:
            return _result('密码长度请设置在 8–128 位之间。', intent='random')
        alphabet = string.ascii_letters + string.digits + '!@#$%^&*'
        while True:
            value = ''.join(secrets.choice(alphabet) for _ in range(length))
            if (any(c.islower() for c in value) and any(c.isupper() for c in value)
                    and any(c.isdigit() for c in value) and any(c in '!@#$%^&*' for c in value)):
                break
        return _result('`' + value + '`', basis=['已同时包含大小写字母、数字和符号。'], extra=['请妥善保存，不要在不信任的网站重复使用。'], intent='random')
    return None


def tool_text(q):
    if re.search(r'字数统计|字符统计|多少字|统计字数', q):
        body = ''
        m = re.search(r'[：:]\s*(.+)$', q, re.S)
        if m:
            body = m.group(1)
        if not body:
            body = re.sub(r'^(?:请)?(?:帮我)?(?:统计|计算)?(?:一下)?(?:这段|下面|这句)?(?:文字|话)?的?(?:字数|字符数|字符统计|字数统计)[：: ]*', '', q)
        chars = len(re.sub(r'\s', '', body))
        hz = len(re.findall(r'[\u4e00-\u9fff]', body))
        words = len(re.findall(r'[A-Za-z0-9]+', body))
        return _result('共 ' + str(chars) + ' 个非空白字符，其中汉字 ' + str(hz) + ' 个、英文/数字词 ' + str(words) + ' 个。', extra=['空白字符未计入。'], intent='text')
    m = re.search(r'(?:base64|Base64)\s*(编码|解码)?\s*[：:]?\s*(.+)', q)
    if m:
        mode, body = m.group(1) or '编码', m.group(2).strip()
        try:
            if mode == '解码':
                out = base64.b64decode(body.encode(), validate=True).decode('utf-8', errors='replace')
            else:
                out = base64.b64encode(body.encode()).decode()
        except Exception:
            return _result('Base64 内容无法处理，请检查输入。', intent='text')
        return _result('`' + out[:800] + '`', extra=['本地计算，未上传内容。'], intent='text')
    if re.search(r'json\s*(?:格式化|美化)|格式化\s*json', q, re.I):
        m = re.search(r'[：:]\s*(.+)$', q, re.S)
        if not m:
            return _result('请在冒号后给出要格式化的 JSON。', intent='text')
        try:
            obj = json.loads(m.group(1))
            pretty = json.dumps(obj, ensure_ascii=False, indent=2)
        except Exception:
            return _result('JSON 解析失败，请检查语法。', intent='text')
        return _result('已格式化 JSON，共 ' + str(len(pretty)) + ' 个字符。', extra=['```json\n' + pretty[:1200] + '\n```'], intent='text')
    return None


def tool_calendar(c, u, r, q):
    if not re.search(r'我的日程|我的待办|我的提醒|查日程|有哪些待办|今天.*待办|待办事项', q):
        return None
    if r == 'guest':
        return _result('登录后可以查看你的日程和待办。', intent='calendar')
    records = [x for x in rows(c, 25, u, limit=None) if x['state'] == '待办']
    if not records:
        return _result('你当前没有待办事项。', intent='calendar')
    basis = []
    for x in records[:8]:
        line = str(x.get('due') or '') + ((' ' + str(x.get('time'))) if x.get('time') else '') + ' · ' + str(x.get('title', ''))
        basis.append(mask(line)[:120])
    return _result('你有 ' + str(len(records)) + ' 项待办' + ('，以下列出前 ' + str(len(basis)) + ' 项。' if len(records) > len(basis) else '。'), basis=basis, intent='calendar')


# ---------- search & web ----------
def _search_provider(q, count=5):
    if env('SEARCH_URL'):
        data = _json(env('SEARCH_URL'), {'query': q, 'q': q, 'count': count, 'max_results': count},
                     headers={'Authorization': 'Bearer ' + env('SEARCH_TOKEN')} if env('SEARCH_TOKEN') else None)
        items = data.get('results') or data.get('items') or ((data.get('web') or {}).get('results')) or []
        out = [dict(title=str(i.get('title', '')), url=str(i.get('url') or i.get('link') or ''), snippet=str(i.get('snippet') or i.get('content') or i.get('description') or '')) for i in items]
        if out:
            return out
    if env('TAVILY_KEY'):
        data = _json('https://api.tavily.com/search', {'api_key': env('TAVILY_KEY'), 'query': q, 'max_results': count}, timeout=12)
        out = [dict(title=str(i.get('title', '')), url=str(i.get('url', '')), snippet=str(i.get('content', ''))) for i in data.get('results', [])]
        if out:
            return out
    if env('SERPER_KEY'):
        data = _json('https://google.serper.dev/search', {'q': q, 'num': count}, headers={'X-API-KEY': env('SERPER_KEY')}, timeout=12)
        out = [dict(title=str(i.get('title', '')), url=str(i.get('link', '')), snippet=str(i.get('snippet', ''))) for i in data.get('organic', [])]
        if out:
            return out
    if env('BRAVE_KEY'):
        data = _json('https://api.search.brave.com/res/v1/web/search?q=' + urllib.parse.quote(q) + '&count=' + str(count),
                     headers={'X-Subscription-Token': env('BRAVE_KEY'), 'Accept': 'application/json'}, timeout=12)
        out = [dict(title=str(i.get('title', '')), url=str(i.get('url', '')), snippet=str(i.get('description', ''))) for i in ((data.get('web') or {}).get('results') or [])]
        if out:
            return out
    # keyless fallback: DuckDuckGo HTML
    _, _, text = _http('https://html.duckduckgo.com/html/?q=' + urllib.parse.quote(q), timeout=10)
    anchors = re.findall(r'<a[^>]+class="[^"]*result__a[^"]*"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', text, re.S | re.I)
    snippets = re.findall(r'class="[^"]*result__snippet[^"]*"[^>]*>(.*?)</(?:a|div|span)>', text, re.S | re.I)
    out = []
    for i, (href, title) in enumerate(anchors[:count]):
        if href.startswith('//'):
            href = 'https:' + href
        if 'uddg=' in href:
            try:
                href = urllib.parse.unquote(urllib.parse.parse_qs(urllib.parse.urlsplit(href).query).get('uddg', [href])[0])
            except Exception:
                pass
        clean_title = re.sub(r'<[^>]+>', '', html.unescape(title)).strip()
        clean_snip = re.sub(r'<[^>]+>', '', html.unescape(snippets[i])).strip() if i < len(snippets) else ''
        if clean_title and href.startswith('http'):
            out.append(dict(title=clean_title, url=href, snippet=clean_snip))
    return out


def tool_search(q):
    if not re.search(r'搜索|搜一下|搜搜|搜一搜|百度一下|谷歌一下|联网搜索|网上搜索|帮我查资料|查资料', q):
        return None
    query = re.sub(r'^(?:请|帮我)?\s*(?:联网)?(?:搜索一下|搜索|搜一下|搜搜|搜一搜|搜|百度一下|百度|谷歌一下|谷歌|网上搜索|查资料|查一下|查询)\s*[：:，,]?\s*', '', q).strip()
    query = re.sub(r'^(?:一下|关于|有关|资料)\s*', '', query).strip() or q
    query = query[:160]
    if len(query) < 2:
        return _result('请告诉我要搜索的关键词。', intent='search')
    try:
        items = _search_provider(query, 5)
    except Exception:
        items = []
    if not items:
        return _result('搜索服务暂时不可用，我没有拿到可靠的实时结果。可以稍后重试或补充更具体的关键词。', intent='search')
    basis = [(x['title'] + ((' — ' + x['snippet'][:80]) if x.get('snippet') else '')) for x in items[:5]]
    sources = [link(x['title'], x['url']) for x in items[:5]]
    return _result('为你找到关于“' + query[:40] + '”的以下参考结果。', basis=basis, extra=['外部网页结果需结合来源权威性自行判断。'], sources=sources, intent='search')


def tool_fetch(q):
    m = re.search(r'https?://[^\s<>"\')]+', q)
    if not m or not (q.strip()==m.group(0) or re.search('读取|打开|浏览|总结|提取|访问|抓取|网页|接口',q)):
        return None
    url = m.group(0).rstrip('，。；、,.;')
    try:
        final, ctype, body = _http(url, timeout=10, maxbytes=350000)
    except ToolError as exc:
        return _result('网页读取失败：' + str(exc) + '。', intent='fetch')
    if 'json' in ctype.lower():
        try:
            obj = json.loads(body)
            pretty = json.dumps(obj, ensure_ascii=False, indent=2)[:1500]
            return _result('已读取 JSON 接口返回，内容如下：' + pretty[:600] + ('…' if len(pretty) > 600 else ''), extra=['已截取返回内容；完整数据请打开来源链接。'],
                           sources=[link(final, final)], intent='fetch')
        except Exception:
            pass
    if 'html' in ctype.lower() or '<html' in body[:2000].lower():
        title, text = _extract_text(body)
        title = title or final
    else:
        title, text = final, re.sub(r'\s+', ' ', body).strip()
    if not text:
        return _result('页面没有可提取的正文内容。', sources=[link(title, final)], intent='fetch')
    snippet = text[:360]
    return _result('已读取《' + title + '》，正文约 ' + str(len(text)) + ' 字。开头内容：' + snippet + ('…' if len(text) > len(snippet) else ''),
                   extra=['为保证安全与速度，正文已截取；完整内容请打开来源链接。'], sources=[link(title, final)], intent='fetch')


def run(c, u, r, q):
    """Return a structured tool answer or None when no tool applies."""
    if not isinstance(q, str) or not q.strip():
        return None
    if '〔隐藏〕' in q or '〔邮箱〕' in q or '****' in q:
        return None
    if re.search(r'提醒我|叫我|闹钟|倒计时',q):
        return tool_reminder(c,u,r,q)
    if '://' in q:return tool_fetch(q)
    if re.match(r'^(?:请|帮我)?(?:联网|网上)?搜',q):return tool_search(q)
    checks = [tool_time, tool_calculate, tool_units, tool_currency, tool_weather, tool_geo, tool_ip, tool_wiki,
              tool_dictionary, tool_translate, lambda x: tool_reminder(c, u, r, x), tool_news, tool_finance, tool_maps,
              tool_holiday, tool_random, tool_text, lambda x: tool_calendar(c, u, r, x), tool_search, tool_fetch]
    for fn in checks:
        try:
            out = fn(q)
        except Exception:
            out = None
        if out:
            return out
    return None
