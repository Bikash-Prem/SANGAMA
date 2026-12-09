{{- define "sangama.labels" -}}
app.kubernetes.io/part-of: sangama
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
{{- end -}}

{{- define "sangama.podSecurity" -}}
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  runAsGroup: 10001
  fsGroup: 10001
  seccompProfile: { type: RuntimeDefault }
{{- end -}}

{{- define "sangama.containerSecurity" -}}
securityContext:
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities: { drop: ["ALL"] }
{{- end -}}

{{- define "sangama.apiEnv" -}}
envFrom:
  - secretRef: { name: {{ .Values.secretName }} }
env:
  - { name: SANGAMA_ENV, value: {{ .Values.env | quote }} }
  - { name: REDIS_URL, value: {{ .Values.redisUrl | quote }} }
  - { name: SANGAMA_CORS_ORIGINS, value: {{ .Values.corsOrigins | quote }} }
  - { name: SANGAMA_PUBLIC_URL, value: "https://{{ .Values.host }}" }
  - { name: OTEL_EXPORTER_OTLP_ENDPOINT, value: "http://otel-collector:4318" }
{{- end -}}
