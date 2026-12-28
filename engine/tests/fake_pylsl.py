import itertools
import time

__version__ = "fake"
_uids = itertools.count(1)
NETWORK = []


def library_version():
    return 0


def local_clock():
    return time.perf_counter()


class XMLElement:
    def __init__(self, name="", value=""):
        self.name = name
        self.value = value
        self.children = []
        self.parent = None

    def append_child(self, name):
        child = XMLElement(name)
        child.parent = self
        self.children.append(child)
        return child

    def append_child_value(self, name, value):
        child = self.append_child(name)
        child.value = value
        return self

    def child(self, name):
        for c in self.children:
            if c.name == name:
                return c
        return XMLElement("")

    def child_value(self, name):
        return self.child(name).value

    def next_sibling(self):
        if self.parent is None:
            return XMLElement("")
        siblings = self.parent.children
        i = siblings.index(self)
        return siblings[i + 1] if i + 1 < len(siblings) else XMLElement("")

    def empty(self):
        return self.name == ""


FORMATS = {"float32": 1, "double64": 2, "string": 3, "int32": 4, "int16": 5, "int8": 6, "int64": 7}


class StreamInfo:
    def __init__(self, name="untitled", type="", channel_count=1, nominal_srate=0.0,
                 channel_format="float32", source_id=""):
        self._name, self._type = name, type
        self._count, self._rate = channel_count, nominal_srate
        self._format = FORMATS.get(channel_format, channel_format)
        self._source_id = source_id
        self._uid = f"uid-{next(_uids)}"
        self._desc = XMLElement("desc")
        self._created = local_clock()

    def name(self): return self._name
    def type(self): return self._type
    def channel_count(self): return self._count
    def nominal_srate(self): return self._rate
    def channel_format(self): return self._format
    def source_id(self): return self._source_id
    def hostname(self): return "testhost"
    def uid(self): return self._uid
    def created_at(self): return self._created
    def desc(self): return self._desc


class StreamOutlet:
    def __init__(self, info, chunk_size=0, max_buffered=360):
        self.info_obj = info
        self.samples = []
        self.inlets = 0
        NETWORK.append(self)

    def push_sample(self, x, timestamp=0.0, pushthrough=True):
        self.samples.append((list(x), timestamp))

    def have_consumers(self):
        return self.inlets > 0

    def __del__(self):
        try:
            NETWORK.remove(self)
        except ValueError:
            pass


class StreamInlet:
    def __init__(self, info, max_buflen=360, max_chunklen=0, recover=True, processing_flags=0):
        self.outlet = next(o for o in NETWORK if o.info_obj is info)
        self.position = len(self.outlet.samples)
        self.outlet.inlets += 1

    def info(self, timeout=32000000.0):
        return self.outlet.info_obj

    def pull_chunk(self, timeout=0.0, max_samples=1024):
        items = self.outlet.samples[self.position:self.position + max_samples]
        self.position += len(items)
        if not items:
            time.sleep(min(timeout, 0.01))
        return [s for s, _ in items], [t for _, t in items]


def resolve_streams(wait_time=1.0):
    return [o.info_obj for o in NETWORK]


def resolve_byprop(prop, value, minimum=1, timeout=1.0):
    return [o.info_obj for o in NETWORK if getattr(o.info_obj, prop)() == value]
