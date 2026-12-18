def validate_samples(items):
    if not isinstance(items,list) or not items:
        raise ValueError('缺少示例')
    seen=set()
    for item in items:
        if not isinstance(item,dict) or set(item)!={'title','detail','scope','source'}:
            raise ValueError('示例字段不匹配')
        if not all(isinstance(v,str) and v.strip() for v in item.values()):
            raise ValueError('示例必须为非空文本')
        if item['scope'] not in ('公共','员工','学员') or not item['source'].startswith('虚构示例 · '):
            raise ValueError('示例范围或来源无效')
        key=(item['scope'],item['title'].strip())
        if key in seen:
            raise ValueError('重复示例')
        seen.add(key)
    return items
