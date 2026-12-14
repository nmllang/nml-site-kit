from pathlib import PurePosixPath


def route(rel):
    path = PurePosixPath(rel)
    prefix = {'content': '/', 'docs': '/dev/', 'versions': '/'}[path.parts[0]]
    parts = list(path.with_suffix('').parts[1:])
    if parts[-1] == 'index':
        parts.pop()
    return prefix + ''.join(part + '/' for part in parts)
