"""Retain the last update failure without changing recovery or verification."""


def patch_validation(source):
    marker = 'fmt.Errorf("script_selftest_failed: %w", e)'
    if marker in source:
        return source
    anchor = '\tcount, e := r.SelfTest(check, m.cfg.Vectors)\n'
    if source.count(anchor) != 1 or source.count('\t"errors"\n') != 1:
        raise ValueError('Validation diagnostics source contract changed')
    source = source.replace('\t"errors"\n', '\t"errors"\n\t"fmt"\n', 1)
    return source.replace(anchor, anchor + '''\tif errors.Is(e, context.DeadlineExceeded) || errors.Is(e, context.Canceled) {
\t\treturn nil, fmt.Errorf("script_selftest_failed: %w", e)
\t}
''', 1)


def patch_startup(source):
    if 'func (s *playbackRepairService) check() <-chan struct{} {' in source:
        if 'defer signalReady()' not in source:
            raise ValueError('Incomplete local initialization signal')
        return source
    start = source.index('func (s *playbackRepairService) check() {')
    end = source.index('func (s *playbackRepairService) resolve(', start)
    block = source[start:end]
    replacements = (
        ('check() {', 'check() <-chan struct{} {'),
        ('\t\treturn\n\t}\n\tjob, stop :=', '\t\treturn nil\n\t}\n\tjob, stop :='),
        ('\tgo func() {\n\t\tdefer stop()', '''\tready := make(chan struct{})
\tvar readyOnce sync.Once
\tsignalReady := func() { readyOnce.Do(func() { close(ready) }) }
\tgo func() {
\t\tdefer stop()
\t\tdefer signalReady()'''),
        ('\t\t\t\tif err == nil && valid {', '\t\t\t\tsignalReady()\n\t\t\t\tif err == nil && valid {'),
        ('\t}()\n}\n', '\t}()\n\treturn ready\n}\n'),
    )
    for old, new in replacements:
        if block.count(old) != 1:
            raise ValueError('Repair startup source contract changed: ' + old)
        block = block.replace(old, new, 1)
    return source[:start] + block + source[end:]


def patch_startup_gate(source):
    new = '\tif localReady := s.repair.check(); localReady != nil {\n\t\t<-localReady\n\t}\n'
    if new in source:
        return source
    old = '\ts.repair.check()\n'
    if source.count(old) != 1:
        raise ValueError('Server startup initialization contract changed')
    return source.replace(old, new, 1)


def patch(source):
    if 'LastFailureStage' in source:
        if 's.lastFailureReason = err.Error()' not in source:
            raise ValueError('Incomplete repair failure diagnostics')
        return source
    replacements = (
        ('type playbackRepairStatus struct {', '''type playbackRepairStatus struct {
\tLastFailureAt int64 `json:"last_failure_at,omitempty"`
\tLastFailureStage string `json:"last_failure_stage,omitempty"`
\tLastFailureReason string `json:"last_failure_reason,omitempty"`'''),
        ('type playbackRepairService struct {', '''type playbackRepairService struct {
\tlastFailureAt int64
\tlastFailureStage, lastFailureReason string'''),
        ('out := playbackRepairStatus{Supported:', 'out := playbackRepairStatus{LastFailureAt: s.lastFailureAt, LastFailureStage: s.lastFailureStage, LastFailureReason: s.lastFailureReason, Supported:'),
        ('\t\tvar updated bool\n', '\t\tvar updated bool\n\t\tstage := "waiting"\n'),
        ('\t\t\terr = s.drainRetired()', '\t\t\tstage = "retirement"\n\t\t\terr = s.drainRetired()'),
        ('\t\t\t\t\tm, err = s.factory(job)', '\t\t\t\t\tstage = "initialization"\n\t\t\t\t\tm, err = s.factory(job)'),
        ('\t\t\t\t\terr = m.Check(job)', '\t\t\t\t\tstage = "update"\n\t\t\t\t\terr = m.Check(job)'),
        ('\t\t\ts.event = "check_failed"', '''\t\t\ts.lastFailureAt = s.lastChecked
\t\t\ts.lastFailureStage = stage
\t\t\ts.lastFailureReason = err.Error()
\t\t\ts.event = "check_failed"'''),
    )
    for old, new in replacements:
        if source.count(old) != 1:
            raise ValueError('Repair diagnostics source contract changed: ' + old)
        source = source.replace(old, new, 1)
    return source
