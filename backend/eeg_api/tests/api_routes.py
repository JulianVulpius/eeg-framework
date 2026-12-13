from dataclasses import dataclass, field

from django.urls import URLPattern, URLResolver, get_resolver
from django.utils.regex_helper import normalize

METHODS = ('get', 'post', 'put', 'patch', 'delete')
WRITE_METHODS = ('post', 'put', 'patch', 'delete')
MISSING_PK = '999999'
SAMPLE_VALUES = {'pk': MISSING_PK, 'table_name': 'event', 'kind': 'subjects'}


@dataclass
class Route:
    path: str
    template: str
    params: tuple
    view: object
    cls: object = None
    methods: dict = field(default_factory=dict)
    basename: str = None

    @property
    def name(self):
        return self.cls.__name__ if self.cls is not None else getattr(self.view, '__name__', '?')

    @property
    def detail(self):
        return 'pk' in self.params

    def flag(self, attribute):
        return bool(getattr(self.cls, attribute, False)) if self.cls is not None else False

    def action(self, method):
        return self.methods.get(method)

    def url(self, **values):
        merged = {name: str(values.get(name, SAMPLE_VALUES.get(name, '1'))) for name in self.params}
        return '/' + self.template % merged

    def label(self, method):
        action = self.action(method)
        return f"{method.upper()} {self.path}  [{self.name}{'.' + action if action else ''}]"


def _walk(patterns, prefix=''):
    for entry in patterns:
        regex = entry.pattern.regex.pattern
        if regex.startswith('^'):
            regex = regex[1:]
        if isinstance(entry, URLResolver):
            yield from _walk(entry.url_patterns, prefix + regex)
        elif isinstance(entry, URLPattern):
            yield prefix + regex, entry


def api_routes():
    routes = []
    for regex, entry in _walk(get_resolver().url_patterns):
        if not regex.startswith('api/'):
            continue
        usable = [(template, tuple(params)) for template, params in normalize(regex) if 'format' not in params]
        if not usable:
            continue
        template, params = usable[0]
        view = entry.callback
        cls = getattr(view, 'cls', None)
        actions = getattr(view, 'actions', None)
        if actions:
            methods = {method: action for method, action in actions.items() if method in METHODS}
        elif cls is not None:
            methods = {method: None for method in METHODS if callable(getattr(cls, method, None))}
        else:
            methods = {'get': None}
        basename = (getattr(view, 'initkwargs', None) or {}).get('basename')
        sample = {name: SAMPLE_VALUES.get(name, '1') for name in params}
        routes.append(Route(path='/' + template % sample, template=template, params=params, view=view, cls=cls,
                            methods=methods, basename=basename))
    return routes


def send(client, method, path, data=None):
    if method == 'get':
        return client.get(path)
    return getattr(client, method)(path, data if data is not None else {}, format='json')


def error_code(response):
    data = getattr(response, 'data', None)
    return data.get('error_code') if isinstance(data, dict) else None
