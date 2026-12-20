"""Use cached container dimensions after any successful source preparation."""

OLD = "\t\t\tjob.VideoHeight = option.Height\n\t\t\treturn"
NEW = "\t\t\tjob.VideoHeight = option.Height\n\t\t\tmarsApplyMediaDimensions(job)\n\t\t\treturn"


def patch(source):
    if source.count(NEW) == 1:
        return source
    if 'marsApplyMediaDimensions(' in source or source.count(OLD) != 1:
        raise ValueError('Unexpected prepared-media dimensions contract')
    return source.replace(OLD, NEW, 1)
