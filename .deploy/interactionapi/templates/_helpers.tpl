{{- define "interactionapi.name" -}}
{{- default .Chart.Name .Values.nameOverride -}}
{{- end }}

{{- define "interactionapi.fullname" -}}
{{- if .Values.fullnameOverride -}}
{{- .Values.fullnameOverride -}}
{{- else -}}
{{- printf "%s-%s" .Release.Name (include "interactionapi.name" .) -}}
{{- end -}}
{{- end }}

