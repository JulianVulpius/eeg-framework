import re
from html.parser import HTMLParser

_KEEP = {'p', 'br', 'strong', 'b', 'em', 'i', 'u', 's', 'h1', 'h2', 'h3', 'h4', 'ol', 'li', 'blockquote', 'a', 'span',
         'sub', 'sup', 'pre', 'code', 'img'}
_VOID = {'br', 'img', 'hr', 'input', 'meta', 'link', 'source', 'wbr', 'area', 'base', 'col', 'embed', 'track'}
_DROP = {'script', 'style', 'iframe', 'object', 'embed', 'template', 'noscript', 'svg', 'math', 'head', 'title',
         'textarea', 'select', 'button', 'form', 'audio', 'video', 'canvas', 'applet', 'frame', 'frameset'}
_CLASS = re.compile(r'ql-(align-(center|right|justify)|indent-[1-8]|direction-rtl|size-(small|large|huge))')
_LIST_KINDS = {'bullet', 'ordered', 'checked', 'unchecked'}
_LINK = re.compile(r'(https?://|mailto:)', re.IGNORECASE)
_IMAGE = re.compile(r'data:image/(png|jpeg|jpg|gif|webp);base64,[A-Za-z0-9+/=\s]+')
MAX_TEXT_NODES, MAX_TEXT_DEPTH, MAX_IMAGE_CHARS = 5000, 40, 3_000_000


class _TextTree(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = []
        self.stack = []
        self.lists = []
        self.dropping = []
        self.count = 0

    def _children(self):
        return self.stack[-1][1] if self.stack else self.root

    def handle_starttag(self, tag, attrs):
        attrs = {name: value or '' for name, value in attrs}
        opens = tag not in _VOID
        if self.dropping or tag in _DROP or (tag == 'span' and 'ql-ui' in attrs.get('class', '').split()):
            if opens:
                self.dropping.append(tag)
            return
        if tag in ('ul', 'ol'):
            self.lists.append(self._list_kind(tag, attrs))
            tag = 'ol'
        has_room = self.count < MAX_TEXT_NODES and len(self.stack) < MAX_TEXT_DEPTH
        node = self._node(tag, attrs) if tag in _KEEP and has_room else None
        children = self._children()
        if node is not None:
            self.count += 1
            children.append(node)
            children = node['c']
        if opens:
            self.stack.append((tag, children))

    @staticmethod
    def _list_kind(tag, attrs):
        checked = {'true': 'checked', 'false': 'unchecked'}.get(attrs.get('data-checked', '').lower())
        return checked or ('bullet' if tag == 'ul' else 'ordered')

    def _current_list(self):
        return self.lists[-1] if self.lists else 'bullet'

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in _VOID:
            self.handle_endtag(tag)

    def _node(self, tag, attrs):
        node = {'t': tag, 'c': []}
        classes = ' '.join(name for name in attrs.get('class', '').split() if _CLASS.fullmatch(name))
        if classes:
            node['k'] = classes
        if tag == 'li':
            kind = attrs.get('data-list', '').lower()
            node['l'] = kind if kind in _LIST_KINDS else self._current_list()
        elif tag == 'a':
            link = attrs.get('href', '').strip()
            if _LINK.match(link) and len(link) <= 2000:
                node['h'] = link
        elif tag == 'img':
            source = attrs.get('src', '').strip()
            if not _IMAGE.fullmatch(source) or len(source) > MAX_IMAGE_CHARS:
                return None
            node['s'] = re.sub(r'\s+', '', source)
            node['a'] = attrs.get('alt', '')[:300]
        return node

    def handle_endtag(self, tag):
        if self.dropping:
            if tag == self.dropping[-1]:
                self.dropping.pop()
            return
        tag = 'ol' if tag == 'ul' else tag
        open_tags = [name for name, _children in self.stack]
        if tag not in open_tags:
            return
        while True:
            closed, _children = self.stack.pop()
            if closed == 'ol' and self.lists:
                self.lists.pop()
            if closed == tag:
                return

    def handle_data(self, data):
        if self.dropping or not data:
            return
        children = self._children()
        if children and isinstance(children[-1], str):
            children[-1] += data
        elif self.count < MAX_TEXT_NODES:
            self.count += 1
            children.append(data)


def text_nodes(html):
    if not isinstance(html, str) or not html.strip():
        return []
    parser = _TextTree()
    parser.feed(html)
    parser.close()
    return parser.root if _has_content(parser.root) else []


def _has_content(nodes):
    for node in nodes:
        if isinstance(node, str):
            if node.strip():
                return True
        elif node.get('t') == 'img' or _has_content(node.get('c') or []):
            return True
    return False
