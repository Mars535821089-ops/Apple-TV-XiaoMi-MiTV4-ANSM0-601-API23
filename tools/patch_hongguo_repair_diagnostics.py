"""Retain the last update failure without changing recovery or verification."""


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
