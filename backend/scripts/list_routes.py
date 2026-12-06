from django.urls import get_resolver


def walk(patterns, prefix=""):
    for p in patterns:
        if hasattr(p, "url_patterns"):
            walk(p.url_patterns, prefix + str(p.pattern))
            continue
        full = prefix + str(p.pattern)
        if not full.startswith("api/"):
            continue
        cb = p.callback
        cls = getattr(cb, "view_class", None) or getattr(cb, "cls", None)
        if cls is not None:
            methods = [m.upper() for m in cls.http_method_names
                       if m != "options" and hasattr(cls, m)]
            view = cls.__name__
        else:
            methods = []
            view = getattr(cb, "__name__", "?")
        print(f"/{full} | {','.join(methods)} | name={p.name} | view={view}")


walk(get_resolver().url_patterns)