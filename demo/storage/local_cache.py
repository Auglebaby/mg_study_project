import heapq, itertools, threading, time
class LocalCache:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._lock, self._data = threading.RLock(), {}
        self._heap, self._seq = [], itertools.count()
    def _purge(self):
        now = self._clock()
        while self._heap and self._heap[0][0] <= now:
            exp, _, key = heapq.heappop(self._heap)
            item = self._data.get(key)
            if item is not None and item[1] == exp:
                del self._data[key]
    def get(self, key):
        with self._lock:
            self._purge()
            item = self._data.get(key)
            return None if item is None else item[0]
    def setex(self, key, seconds, value):
        with self._lock:
            self._purge()
            exp = self._clock() + seconds
            self._data[key] = [value, exp]
            heapq.heappush(self._heap, (exp, next(self._seq), key))
            return True
    def set(self,key,value,*,nx,ex):
        with self._lock:
            self._purge()
            if nx and key in self._data:return False
            return self.setex(key,ex,value)
    def incr(self, key):
        with self._lock:
            self._purge()
            item = self._data.get(key)
            if item is None:
                item = self._data[key] = [0, None]
            if type(item[0]) is not int: raise TypeError("incr requires an integer")
            item[0] += 1
            return item[0]
    def expire(self, key, seconds):
        with self._lock:
            self._purge()
            item = self._data.get(key)
            if item is None: return False
            item[1] = self._clock() + seconds
            heapq.heappush(self._heap, (item[1], next(self._seq), key))
            return True
    def delete(self, *keys):
        with self._lock:
            self._purge()
            return sum(self._data.pop(k, None) is not None for k in keys)
    def ping(self):
        return True
