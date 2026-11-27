# Client catalogue

Every operation of every sub-client, generated from the library's public API
(`PublicAPI.Shipped.txt`, version 0.1.0). Use it to find the exact method name,
parameter order and return type before writing a call.

Conventions in the signatures below:

- `ct` = `CancellationToken cancellationToken = default` (always the last parameter; pass
  it by name, `cancellationToken: ct`, when you skip optional parameters).
- Type names are shown without namespaces. Model/query types live in the namespace of the
  sub-client (`Dynatrace.Api.Client.Environment.V2`, `….Configuration.V1`, `….Platform.Grail`,
  `….Account.Iam`, …); `DynatraceTime`, `DynatracePage<T>`, `DynatraceBinaryResponse` are in
  `Dynatrace.Api.Client`.
- `IAsyncEnumerable<T>` = all pages, lazily (`await foreach`). `Task<DynatracePage<T>>` = one
  page (`nextPageKey: null` for the first). Anything else is one response.
- Accessor paths start from the client variable: `environment` = `DynatraceEnvironmentClient`,
  `platform` = `DynatracePlatformClient`, `account` = `DynatraceAccountClient`.
  `ActiveGatesRemoteConfiguration` and `OneAgentsRemoteConfiguration` share the class
  `RemoteConfigurationClient`.

Sections: [Environment API v2](#environment-api-v2--environmentenvironmentv2-api-token-or-oauth) ·
[Environment API v1](#environment-api-v1--environmentenvironmentv1-api-token-only) ·
[Configuration API v1](#configuration-api-v1--environmentconfigurationv1-api-token-only) ·
[Platform](#platform--dynatraceplatformclient-oauth-appsdynatracecom) ·
[Account Management](#account-management--dynatraceaccountclient-oauth-apidynatracecom)

Models are not listed here: their properties are the PascalCase form of the Dynatrace JSON
field names (`id` → `Id`, `displayName` → `DisplayName`, `offlineSince` → `OfflineSince`),
nullable, with list wrappers unwrapped by `ListAsync`/`DynatracePage<T>.Items`. Use your IDE /
the Dynatrace API docs for a model's fields; undeclared fields end up in `AdditionalProperties`.

Find a capability quickly with grep, e.g. `grep -n "Ingest" references/clients.md`.

## Environment API v2 — `environment.EnvironmentV2.*` (API token or OAuth)

### `environment.EnvironmentV2.ActiveGateAutoUpdateConfiguration` — `ActiveGateAutoUpdateConfigurationClient`

```text
GetAsync(string activeGateId, ct) → Task<ActiveGateAutoUpdateConfig>
GetGlobalAsync(ct) → Task<ActiveGateGlobalAutoUpdateConfig>
UpdateAsync(string activeGateId, string setting, ct) → Task
UpdateGlobalAsync(string setting, ct) → Task
ValidateAsync(string activeGateId, string setting, ct) → Task
ValidateGlobalAsync(string setting, ct) → Task
```

### `environment.EnvironmentV2.ActiveGateAutoUpdateJobs` — `ActiveGateAutoUpdateJobsClient`

```text
CreateAsync(string activeGateId, string targetVersion, ct) → Task<UpdateJob>
DeleteJobAsync(string activeGateId, string jobId, ct) → Task
GetForActiveGateAsync(string activeGateId, UpdateJobsQuery? query = null, ct) → Task<UpdateJobList>
GetJobAsync(string activeGateId, string jobId, ct) → Task<UpdateJob>
GetPageAsync(UpdateJobsQuery? query = null, string? nextPageKey = null, ct) → Task<DynatracePage<UpdateJobList>>
ListAsync(UpdateJobsQuery? query = null, ct) → IAsyncEnumerable<UpdateJobList>
ValidateAsync(string activeGateId, string targetVersion, ct) → Task
```

### `environment.EnvironmentV2.ActiveGates` — `ActiveGatesClient`

```text
GetAsync(string activeGateId, ct) → Task<ActiveGate>
GetPageAsync(ActiveGatesQuery? query = null, string? nextPageKey = null, ct) → Task<DynatracePage<ActiveGate>>
ListAsync(ActiveGatesQuery? query = null, ct) → IAsyncEnumerable<ActiveGate>
```

### `environment.EnvironmentV2.ApiTokens` — `ApiTokensClient`

```text
CreateAsync(string name, IEnumerable<string> scopes, bool? personalAccessToken = null, DynatraceTime? expirationDate = null, ct) → Task<ApiTokenCreated>
DeleteAsync(string tokenId, ct) → Task
GetAsync(string tokenId, ct) → Task<ApiToken>
GetPageAsync(string? apiTokenSelector = null, string? fields = null, DynatraceTime? from = null, DynatraceTime? to = null, string? sort = null, string? nextPageKey = null, ct) → Task<DynatracePage<ApiToken>>
ListAsync(string? apiTokenSelector = null, string? fields = null, DynatraceTime? from = null, DynatraceTime? to = null, string? sort = null, ct) → IAsyncEnumerable<ApiToken>
LookupAsync(string token, ct) → Task<ApiToken>
UpdateAsync(string tokenId, ApiTokenUpdate update, ct) → Task
```

### `environment.EnvironmentV2.AuditLogs` — `AuditLogsClient`

```text
GetAsync(string logId, ct) → Task<AuditLogEntry>
GetPageAsync(string? filter = null, DynatraceTime? from = null, DynatraceTime? to = null, string? sort = null, int? pageSize = null, string? nextPageKey = null, ct) → Task<DynatracePage<AuditLogEntry>>
ListAsync(string? filter = null, DynatraceTime? from = null, DynatraceTime? to = null, string? sort = null, int? pageSize = null, ct) → IAsyncEnumerable<AuditLogEntry>
```

### `environment.EnvironmentV2.CredentialVault` — `CredentialVaultClient`

```text
CreateAsync(Credentials credentials, ct) → Task<CredentialsId>
DeleteAsync(string credentialId, ct) → Task
GetAsync(string credentialId, ct) → Task<CredentialsResponseElement>
GetPageAsync(string? type = null, string? name = null, string? user = null, string? scope = null, int? pageSize = null, string? nextPageKey = null, ct) → Task<DynatracePage<CredentialsResponseElement>>
ListAsync(string? type = null, string? name = null, string? user = null, string? scope = null, int? pageSize = null, ct) → IAsyncEnumerable<CredentialsResponseElement>
UpdateAsync(string credentialId, Credentials credentials, ct) → Task<CredentialsId?>
```

### `environment.EnvironmentV2.CustomTags` — `CustomTagsClient`

```text
AddAsync(string entitySelector, IEnumerable<AddEntityTag> tags, DynatraceTime? from = null, DynatraceTime? to = null, ct) → Task<AddedEntityTags>
DeleteAsync(string key, string entitySelector, string? value = null, bool? deleteAllWithKey = null, DynatraceTime? from = null, DynatraceTime? to = null, ct) → Task<DeletedEntityTags>
GetPageAsync(string entitySelector, DynatraceTime? from = null, DynatraceTime? to = null, string? nextPageKey = null, ct) → Task<DynatracePage<MeTag>>
ListAsync(string entitySelector, DynatraceTime? from = null, DynatraceTime? to = null, ct) → IAsyncEnumerable<MeTag>
```

### `environment.EnvironmentV2.Entities` — `EntitiesClient`

```text
CreateCustomDeviceAsync(CustomDeviceCreation device, bool? uiBased = null, ct) → Task
DeleteSecurityContextAsync(string entitySelector, DynatraceTime? from = null, DynatraceTime? to = null, ct) → Task<SecurityContextResult>
GetAsync(string entityId, DynatraceTime? from = null, DynatraceTime? to = null, string? fields = null, ct) → Task<Entity>
GetPageAsync(string entitySelector, DynatraceTime? from = null, DynatraceTime? to = null, string? fields = null, string? sort = null, int? pageSize = null, string? nextPageKey = null, ct) → Task<DynatracePage<Entity>>
GetTypeAsync(string entityType, ct) → Task<EntityType>
ListAsync(string entitySelector, DynatraceTime? from = null, DynatraceTime? to = null, string? fields = null, string? sort = null, int? pageSize = null, ct) → IAsyncEnumerable<Entity>
ListTypesAsync(int? pageSize = 50, ct) → IAsyncEnumerable<EntityType>
SetSecurityContextAsync(string entitySelector, IEnumerable<string> securityContext, DynatraceTime? from = null, DynatraceTime? to = null, ct) → Task<SecurityContextResult>
```

### `environment.EnvironmentV2.Events` — `EventsClient`

```text
GetAsync(string eventId, ct) → Task<Event>
GetPageAsync(string? eventSelector = null, string? entitySelector = null, DynatraceTime? from = null, DynatraceTime? to = null, int? pageSize = null, string? nextPageKey = null, ct) → Task<DynatracePage<Event>>
GetPropertyAsync(string propertyKey, ct) → Task<EventPropertyDetails>
GetTypeAsync(string eventType, ct) → Task<EventTypeInfo>
IngestAsync(EventIngest ingest, ct) → Task<JsonElement>
ListAsync(string? eventSelector = null, string? entitySelector = null, DynatraceTime? from = null, DynatraceTime? to = null, int? pageSize = null, ct) → IAsyncEnumerable<Event>
ListPropertiesAsync(int? pageSize = null, ct) → IAsyncEnumerable<EventPropertyDetails>
ListTypesAsync(int? pageSize = null, ct) → IAsyncEnumerable<EventTypeInfo>
```

### `environment.EnvironmentV2.Extensions` — `ExtensionsClient`

```text
CreateEnvironmentConfigurationAsync(string extensionName, string extensionVersion, ct) → Task<ExtensionEnvironmentConfigurationVersion>
CreateMonitoringConfigurationsAsync(string extensionName, IEnumerable<MonitoringConfigurationDto> configurations, ct) → Task<IReadOnlyList<MonitoringConfigurationResponse>>
DeleteAsync(string extensionName, string extensionVersion, ct) → Task<Extension>
DeleteEnvironmentConfigurationAsync(string extensionName, ct) → Task<ExtensionEnvironmentConfigurationVersion>
DeleteMonitoringConfigurationAsync(string extensionName, string configurationId, ct) → Task
ExecuteMonitoringConfigurationActionsAsync(string extensionName, string configurationId, JsonElement actions, ct) → Task<ExecuteActionsResponse>
GetActiveGateGroupsAsync(string extensionName, string extensionVersion, ct) → Task<ActiveGateGroupsInfo>
GetAlertTemplateAsync(string extensionName, string assetId, ct) → Task<AlertTemplate>
GetAsync(string extensionName, string extensionVersion, ct) → Task<Extension>
GetConfigurationSchemaAsync(string extensionName, string extensionVersion, ct) → Task<JsonElement>
GetContentAsync(string extensionName, string extensionVersion, string accept, ct) → Task<byte[]>
GetEnvironmentConfigurationAssetsAsync(string extensionName, ct) → Task<ExtensionAssets>
GetEnvironmentConfigurationAsync(string extensionName, ct) → Task<ExtensionEnvironmentConfigurationVersion>
GetJmxProcessAsync(string processId, string? hostId = null, ct) → Task<JavaProcessDetails>
GetMonitoringConfigurationAsync(string extensionName, string configurationId, ct) → Task<ExtensionMonitoringConfiguration>
GetMonitoringConfigurationStatusAsync(string extensionName, string configurationId, ct) → Task<ExtensionStatus>
GetPageAsync(string? name = null, string? nextPageKey = null, ct) → Task<DynatracePage<MinimalExtension>>
GetPmiProcessAsync(string processId, string? hostId = null, ct) → Task<PmiProcessDetails>
GetSchemaFileAsync(string schemaVersion, string fileName, ct) → Task<JsonElement>
InstallAsync(string extensionName, string? version = null, ct) → Task<RegisteredExtensionResult>
ListAsync(string? name = null, ct) → IAsyncEnumerable<MinimalExtension>
ListEnvironmentConfigurationEventsAsync(string extensionName, ct) → IAsyncEnumerable<ExtensionEventDTO>
ListInfosAsync(string? name = null, ct) → IAsyncEnumerable<ExtensionInfo>
ListJmxProcessesAsync(string? hostId = null, ct) → Task<IReadOnlyList<JavaProcessContainerList>>
ListMonitoringConfigurationAuditLogsAsync(string extensionName, string configurationId, DynatraceTime? from = null, DynatraceTime? to = null, string? sort = null, ct) → IAsyncEnumerable<ExtensionMonitoringConfigurationAuditLogEntry>
ListMonitoringConfigurationEventsAsync(string extensionName, string configurationId, ct) → IAsyncEnumerable<ExtensionEventDTO>
ListMonitoringConfigurationsAsync(string extensionName, string? version = null, bool? active = null, ct) → IAsyncEnumerable<ExtensionMonitoringConfiguration>
ListMonitoringConfigurationStatusesAsync(string extensionName, ct) → Task<IReadOnlyList<ExtensionStatusWithId>>
ListPmiProcessesAsync(string? hostId = null, ct) → Task<IReadOnlyList<JavaProcessContainerList>>
ListSchemasAsync(string schemaVersion, ct) → Task<SchemaFiles>
ListSchemaVersionsAsync(ct) → Task<IReadOnlyList<string>>
ListVersionsAsync(string extensionName, ct) → IAsyncEnumerable<MinimalExtension>
UpdateEnvironmentConfigurationAsync(string extensionName, string extensionVersion, ct) → Task<ExtensionEnvironmentConfigurationVersion>
UpdateMonitoringConfigurationAsync(string extensionName, string configurationId, JsonElement value, ct) → Task<MonitoringConfigurationResponse>
UploadAsync(string zipFilePath, bool validateOnly = false, ct) → Task<ExtensionUploadResponse>
UploadAsync(Stream zipFile, bool validateOnly = false, ct) → Task<ExtensionUploadResponse>
```

### `environment.EnvironmentV2.Hub` — `HubClient`

```text
GetImageAsync(string encodedUrl, ct) → Task<byte[]>
GetTechnologyDetailsAsync(string slug, ct) → Task<ItemDetails>
ListCategoriesAsync(ct) → Task<CategoryList>
ListItemsAsync(HubItemsQuery? query = null, ct) → Task<ItemList>
```

### `environment.EnvironmentV2.Logs` — `LogsClient`

```text
AggregateAsync(string? query = null, DynatraceTime? from = null, DynatraceTime? to = null, int? timeBuckets = null, int? maxGroupValues = null, IEnumerable<string>? groupBy = null, ct) → Task<AggregatedLog>
ExportAsync(string? query = null, DynatraceTime? from = null, DynatraceTime? to = null, string? sort = null, int? pageSize = null, ct) → IAsyncEnumerable<LogRecord>
GetExportPageAsync(string? query = null, DynatraceTime? from = null, DynatraceTime? to = null, string? sort = null, int? pageSize = null, string? nextPageKey = null, ct) → Task<DynatracePage<LogRecord>>
IngestAsync(JsonElement payload, ct) → Task
SearchAsync(string? query = null, DynatraceTime? from = null, DynatraceTime? to = null, string? sort = null, int? limit = null, ct) → Task<IReadOnlyList<LogRecord>>
```

### `environment.EnvironmentV2.ManagementZones` — `ManagementZonesClient`

```text
GetAsync(string objectId, ct) → Task<ManagementZoneDetails>
```

### `environment.EnvironmentV2.Metrics` — `MetricsClient`

```text
DeleteAsync(string metricId, ct) → Task
GetAsync(string metricId, ct) → Task<MetricDescriptor>
GetPageAsync(MetricsQuery? query = null, string? nextPageKey = null, ct) → Task<DynatracePage<MetricDescriptor>>
GetQueryPageAsync(string metricSelector, string? resolution = null, DynatraceTime? from = null, DynatraceTime? to = null, string? entitySelector = null, string? mzSelector = null, string? nextPageKey = null, ct) → Task<DynatracePage<MetricSeriesCollection>>
IngestAsync(IEnumerable<string> lines, ct) → Task<JsonElement>
ListAsync(MetricsQuery? query = null, ct) → IAsyncEnumerable<MetricDescriptor>
QueryAsync(string metricSelector, string? resolution = null, DynatraceTime? from = null, DynatraceTime? to = null, string? entitySelector = null, string? mzSelector = null, ct) → IAsyncEnumerable<MetricSeriesCollection>
```

### `environment.EnvironmentV2.MonitoringState` — `MonitoringStateClient`

```text
GetPageAsync(string? entitySelector = null, DynatraceTime? from = null, DynatraceTime? to = null, int? pageSize = null, string? nextPageKey = null, ct) → Task<DynatracePage<MonitoredEntityState>>
ListAsync(string? entitySelector = null, DynatraceTime? from = null, DynatraceTime? to = null, int? pageSize = null, ct) → IAsyncEnumerable<MonitoredEntityState>
```

### `environment.EnvironmentV2.NetworkZones` — `NetworkZonesClient`

```text
DeleteAsync(string networkZoneId, ct) → Task
GetAsync(string networkZoneId, ct) → Task<NetworkZone>
GetGlobalConfigurationAsync(ct) → Task<NetworkZoneSettings>
GetHostStatisticsAsync(string networkZoneId, string? filter = null, ct) → Task<NetworkZoneConnectionStatistics>
ListAsync(ct) → IAsyncEnumerable<NetworkZone>
UpdateAsync(string networkZoneId, IEnumerable<string>? alternativeZones = null, string? description = null, ct) → Task<EntityShortRepresentation?>
UpdateGlobalConfigurationAsync(bool networkZonesEnabled, ct) → Task
```

### `environment.EnvironmentV2.Problems` — `ProblemsClient`

```text
AddCommentAsync(string problemId, string message, string? context = null, ct) → Task<Comment?>
CloseAsync(string problemId, string message, ct) → Task<ProblemCloseResult>
DeleteCommentAsync(string problemId, string commentId, ct) → Task
GetAsync(string problemId, string? fields = null, ct) → Task<Problem>
GetCommentAsync(string problemId, string commentId, ct) → Task<Comment>
GetPageAsync(ProblemsQuery? query = null, string? nextPageKey = null, ct) → Task<DynatracePage<Problem>>
ListAsync(ProblemsQuery? query = null, ct) → IAsyncEnumerable<Problem>
ListCommentsAsync(string problemId, int? pageSize = 10, ct) → IAsyncEnumerable<Comment>
UpdateCommentAsync(string problemId, string commentId, string message, string? context = null, ct) → Task
```

### `environment.EnvironmentV2.ActiveGatesRemoteConfiguration` / `environment.EnvironmentV2.OneAgentsRemoteConfiguration` — `RemoteConfigurationClient`

```text
CreateAsync(IEnumerable<string> entities, IEnumerable<RemoteConfigurationManagementOperation> operations, ct) → Task<RemoteConfigurationManagementJob>
GetAsync(string jobId, ct) → Task<RemoteConfigurationManagementJob>
GetCurrentAsync(ct) → Task<RemoteConfigurationManagementJob?>
GetPageAsync(DynatraceTime? from = null, DynatraceTime? to = null, string? nextPageKey = null, ct) → Task<DynatracePage<RemoteConfigurationManagementJobSummary>>
ListAsync(DynatraceTime? from = null, DynatraceTime? to = null, ct) → IAsyncEnumerable<RemoteConfigurationManagementJobSummary>
PreviewAsync(IEnumerable<string> entities, IEnumerable<RemoteConfigurationManagementOperation> operations, ct) → IAsyncEnumerable<RemoteConfigurationManagementJobPreview>
ValidateAsync(IEnumerable<string> entities, IEnumerable<RemoteConfigurationManagementOperation> operations, ct) → Task<RemoteConfigurationManagementValidationResult?>
```

### `environment.EnvironmentV2.SecurityProblems` — `SecurityProblemsClient`

```text
BulkMuteAsync(string reason, IEnumerable<string> securityProblemIds, string? comment = null, ct) → Task<BulkMuteResponse>
BulkMuteRemediationItemsAsync(string securityProblemId, string reason, IEnumerable<string> remediationItemIds, string? comment = null, ct) → Task<BulkMuteResponse>
BulkUnmuteAsync(string reason, IEnumerable<string> securityProblemIds, string? comment = null, ct) → Task<BulkMuteResponse>
BulkUnmuteRemediationItemsAsync(string securityProblemId, string reason, IEnumerable<string> remediationItemIds, string? comment = null, ct) → Task<BulkMuteResponse>
GetAsync(string securityProblemId, string? fields = null, ct) → Task<SecurityProblem>
GetPageAsync(SecurityProblemsQuery? query = null, string? nextPageKey = null, ct) → Task<DynatracePage<SecurityProblem>>
GetRemediationItemAsync(string securityProblemId, string remediationItemId, ct) → Task<RemediationItem>
ListAsync(SecurityProblemsQuery? query = null, ct) → IAsyncEnumerable<SecurityProblem>
ListEventsAsync(string securityProblemId, DynatraceTime? from = null, DynatraceTime? to = null, int? pageSize = null, ct) → IAsyncEnumerable<SecurityProblemEvent>
ListRemediationItemsAsync(string securityProblemId, string? remediationItemSelector = null, ct) → Task<IReadOnlyList<RemediationItem>>
ListRemediationProgressEntitiesAsync(string securityProblemId, string remediationItemId, string? remediationProgressEntitySelector = null, ct) → Task<IReadOnlyList<RemediationProgressEntity>>
ListVulnerableFunctionsAsync(string securityProblemId, string? vulnerableFunctionsSelector = null, string? groupBy = null, ct) → Task<VulnerableFunctionsContainer>
MuteAsync(string securityProblemId, string reason, string? comment = null, ct) → Task
SetRemediationItemMuteStateAsync(string securityProblemId, string remediationItemId, bool muted, string reason, string comment, ct) → Task
UnmuteAsync(string securityProblemId, string reason, string? comment = null, ct) → Task
UpdateRemediationItemsTrackingLinksAsync(string securityProblemId, IEnumerable<JsonElement>? updates = null, IEnumerable<string>? deletes = null, ct) → Task
```

### `environment.EnvironmentV2.Settings` — `SettingsClient`

```text
CreateObjectsAsync(IEnumerable<SettingsObjectCreate> objects, bool validateOnly = false, bool? adminAccess = null, ct) → Task<IReadOnlyList<JsonElement>>
DeleteObjectAsync(string objectId, string? updateToken = null, bool? adminAccess = null, ct) → Task
GetObjectAsync(string objectId, bool? adminAccess = null, ct) → Task<SettingsObject>
GetObjectsPageAsync(SettingsObjectsQuery? query = null, string? nextPageKey = null, ct) → Task<DynatracePage<SettingsObject>>
ListEffectiveValuesAsync(string scope, string? schemaIds = null, string? fields = null, int? pageSize = null, bool? adminAccess = null, ct) → IAsyncEnumerable<EffectiveSettingsValue>
ListObjectsAsync(SettingsObjectsQuery? query = null, ct) → IAsyncEnumerable<SettingsObject>
ListSchemasAsync(string? fields = null, ct) → IAsyncEnumerable<SchemaStub>
UpdateObjectAsync(string objectId, SettingsObjectUpdate update, bool? validateOnly = null, bool? adminAccess = null, ct) → Task
```

### `environment.EnvironmentV2.Slos` — `SlosClient`

```text
CreateAsync(Slo slo, ct) → Task<string?>
DeleteAsync(string sloId, ct) → Task
GetAsync(string sloId, DynatraceTime? from = null, DynatraceTime? to = null, string? timeFrame = "CURRENT", ct) → Task<Slo>
GetPageAsync(SlosQuery? query = null, string? nextPageKey = null, ct) → Task<DynatracePage<Slo>>
ListAsync(SlosQuery? query = null, ct) → IAsyncEnumerable<Slo>
UpdateAsync(Slo slo, ct) → Task
```

### `environment.EnvironmentV2.SyntheticMonitors` — `SyntheticMonitorsClient`

```text
CreateAsync(JsonElement monitor, ct) → Task<MonitorEntityId>
DeleteAsync(string monitorId, ct) → Task
GetAsync(string monitorId, ct) → Task<SyntheticMonitor>
ListAsync(string? monitorSelector = null, ct) → Task<IReadOnlyList<SyntheticMonitorSummary>>
UpdateAsync(string monitorId, JsonElement monitor, ct) → Task
```

### `environment.EnvironmentV2.TenantTokens` — `TenantTokensClient`

```text
CancelRotationAsync(ct) → Task<TenantTokenConfig>
FinishRotationAsync(ct) → Task<TenantTokenConfig>
StartRotationAsync(ct) → Task<TenantTokenConfig>
```

## Environment API v1 — `environment.EnvironmentV1.*` (API token only)

### `environment.EnvironmentV1.ClusterTime` — `ClusterTimeClient`

```text
GetTimeAsync(ct) → Task<DateTimeOffset>
```

### `environment.EnvironmentV1.CustomDevices` — `CustomDevicesClient`

```text
PushAsync(CustomDevicePushMessage message, bool onlyValidDataPoints = false, ct) → Task
```

### `environment.EnvironmentV1.Deployment` — `DeploymentClient`

```text
GetAgentInstallerAsync(string osType, string installerType, AgentInstallerDownloadOptions? options = null, ct) → Task<DynatraceBinaryResponse>
GetAgentInstallerConnectionEndpointsAsync(string? networkZone = "default", ct) → Task<string>
GetAgentInstallerConnectionInfoAsync(string? networkZone = "default", string? version = null, ct) → Task<ConnectionInfo>
GetAgentInstallerLatestMetaInfoAsync(string osType, string installerType, string? flavor = null, string? arch = null, string? bitness = null, ct) → Task<InstallerMetaInfoDto>
GetBoshReleaseAgentAsync(string osType, string version, bool? skipMetadata = null, string? networkZone = null, ct) → Task<DynatraceBinaryResponse>
GetBoshReleaseAgentChecksumAsync(string osType, string version, bool? skipMetadata = null, string? networkZone = null, ct) → Task<BoshReleaseChecksum>
GetGatewayInstallerAsync(string osType, string version = "latest", string? ifNoneMatch = null, ct) → Task<DynatraceBinaryResponse>
GetGatewayInstallerConnectionInfoAsync(string? networkZone = "default", ct) → Task<ActiveGateConnectionInfo>
GetLambdaAgentVersionsAsync(ct) → Task<LatestLambdaLayerNames>
GetOrchestrationAgentAsync(string orchestrationType, string version = "latest", ct) → Task<DynatraceBinaryResponse>
GetOrchestrationAgentSignatureAsync(string orchestrationType, string version = "latest", ct) → Task<DynatraceBinaryResponse>
ListAgentInstallerVersionsAsync(string osType, string installerType, string? flavor = null, string? arch = null, ct) → Task<AgentInstallerVersions>
ListBoshReleaseAgentVersionsAsync(string osType, ct) → Task<BoshReleaseAvailableVersions>
ListGatewayInstallerVersionsAsync(string osType, ct) → Task<ActiveGateInstallerVersions>
```

### `environment.EnvironmentV1.Events` — `EventsClient`

```text
CreateEventAsync(EventCreation creation, ct) → Task
CreateEventAsync(string eventType, string entityId, string source, ct) → Task
```

### `environment.EnvironmentV1.OneAgents` — `OneAgentsClient`

```text
GetPageAsync(OneAgentsQuery? query = null, string? nextPageKey = null, ct) → Task<DynatracePage<HostAgentInfo>>
ListAsync(OneAgentsQuery? query = null, ct) → IAsyncEnumerable<HostAgentInfo>
```

### `environment.EnvironmentV1.SmartscapeHosts` — `SmartscapeHostsClient`

```text
GetPageAsync(SmartscapeHostsQuery? query = null, string? nextPageKey = null, ct) → Task<DynatracePage<SmartscapeHost>>
ListAsync(SmartscapeHostsQuery? query = null, ct) → IAsyncEnumerable<SmartscapeHost>
```

### `environment.EnvironmentV1.SyntheticMonitors` — `SyntheticMonitorsClient`

```text
GetAsync(string monitorId, ct) → Task<SyntheticMonitor>
GetPageAsync(string? monitorType = null, string? nextPageKey = null, ct) → Task<DynatracePage<MonitorCollectionElement>>
ListAsync(string? monitorType = null, ct) → IAsyncEnumerable<MonitorCollectionElement>
```

### `environment.EnvironmentV1.ThirdPartySynthetic` — `ThirdPartySyntheticClient`

```text
ReportSimpleTestAsync(ThirdPartySyntheticTestReport report, ct) → Task
ReportSimpleTestEventAsync(string testId, string name, string locationId, DateTimeOffset timestamp, string state, string eventType, string reason, string engineName, ct) → Task
```

### `environment.EnvironmentV1.Timeseries` — `TimeseriesClient`

```text
RegisterAsync(string metricId, TimeseriesRegistration registration, ct) → Task
```

## Configuration API v1 — `environment.ConfigurationV1.*` (API token only)

### `environment.ConfigurationV1.AlertingProfiles` — `AlertingProfilesClient`

```text
CreateAsync(AlertingProfile profile, ct) → Task<EntityShortRepresentation>
DeleteAsync(string profileId, ct) → Task
GetAsync(string profileId, ct) → Task<AlertingProfile>
GetPageAsync(string? nextPageKey = null, ct) → Task<DynatracePage<EntityShortRepresentation>>
ListAsync(ct) → IAsyncEnumerable<EntityShortRepresentation>
UpdateAsync(AlertingProfile profile, ct) → Task<EntityShortRepresentation?>
```

### `environment.ConfigurationV1.AutoTags` — `AutoTagsClient`

```text
GetAsync(string autoTagId, ct) → Task<AutoTag>
GetPageAsync(int pageSize = 200, string? nextPageKey = null, ct) → Task<DynatracePage<EntityShortRepresentation>>
ListAsync(int pageSize = 200, ct) → IAsyncEnumerable<EntityShortRepresentation>
```

### `environment.ConfigurationV1.Dashboards` — `DashboardsClient`

```text
CreateAsync(Dashboard dashboard, ct) → Task<EntityShortRepresentation>
CreateAsync(JsonElement dashboard, ct) → Task<EntityShortRepresentation>
DeleteAsync(string dashboardId, ct) → Task
GetAsync(string dashboardId, ct) → Task<Dashboard>
GetPageAsync(string? owner = null, IEnumerable<string>? tags = null, string? nextPageKey = null, ct) → Task<DynatracePage<DashboardStub>>
GetShareSettingsAsync(string dashboardId, ct) → Task<DashboardSharing>
ListAsync(string? owner = null, IEnumerable<string>? tags = null, ct) → IAsyncEnumerable<DashboardStub>
UpdateAsync(string dashboardId, Dashboard dashboard, ct) → Task<EntityShortRepresentation?>
UpdateAsync(string dashboardId, JsonElement dashboard, ct) → Task<EntityShortRepresentation?>
UpdateShareSettingsAsync(string dashboardId, DashboardSharing sharing, ct) → Task
ValidateShareSettingsAsync(string dashboardId, DashboardSharing sharing, ct) → Task
```

### `environment.ConfigurationV1.Extensions` — `ExtensionsClient`

```text
CreateInstanceAsync(ExtensionConfigurationDto configuration, ct) → Task<EntityShortRepresentation>
DeleteAsync(string extensionId, ct) → Task
DeleteInstanceAsync(string extensionId, string configurationId, ct) → Task
GetAsync(string extensionId, ct) → Task<Extension>
GetBinaryAsync(string extensionId, ct) → Task<byte[]>
GetGlobalConfigurationAsync(string extensionId, ct) → Task<GlobalExtensionConfiguration>
GetInstanceAsync(string extensionId, string configurationId, ct) → Task<ExtensionConfigurationDto>
GetInstancesPageAsync(string extensionId, int pageSize = 200, string? nextPageKey = null, ct) → Task<DynatracePage<EntityShortRepresentation>>
GetPageAsync(int pageSize = 200, string? nextPageKey = null, ct) → Task<DynatracePage<ExtensionDto>>
ListActiveGateExtensionModulesAsync(ct) → IAsyncEnumerable<EntityShortRepresentation>
ListAsync(int pageSize = 200, ct) → IAsyncEnumerable<ExtensionDto>
ListInstancesAsync(string extensionId, int pageSize = 200, ct) → IAsyncEnumerable<EntityShortRepresentation>
ListStatesAsync(string extensionId, ct) → IAsyncEnumerable<ExtensionState>
UpdateGlobalConfigurationAsync(GlobalExtensionConfiguration configuration, ct) → Task
UpdateInstanceAsync(string configurationId, ExtensionConfigurationDto configuration, ct) → Task<EntityShortRepresentation?>
UploadAsync(string zipFilePath, ct) → Task<EntityShortRepresentation>
UploadAsync(Stream zipFile, string fileName, ct) → Task<EntityShortRepresentation>
ValidateInstanceAsync(ExtensionConfigurationDto configuration, ct) → Task
ValidateUploadAsync(string zipFilePath, ct) → Task
ValidateUploadAsync(Stream zipFile, string fileName, ct) → Task
```

### `environment.ConfigurationV1.GeographicRegions` — `GeographicRegionsClient`

```text
GetIpAddressMappingsAsync(ct) → Task<IPAddressMapping>
UpdateIpAddressMappingsAsync(IEnumerable<IPAddressMappingRule> rules, ct) → Task
```

### `environment.ConfigurationV1.MaintenanceWindows` — `MaintenanceWindowsClient`

```text
CreateAsync(MaintenanceWindow maintenanceWindow, ct) → Task<EntityShortRepresentation>
CreateAsync(string name, string description, string windowType, string suppression, Schedule schedule, string? maintenanceWindowId = null, bool suppressSyntheticMonitorsExecution = false, Scope? scope = null, Recurrence? recurrence = null, ct) → Task<MaintenanceWindowCreated>
DeleteAsync(string maintenanceWindowId, ct) → Task
GetAsync(string maintenanceWindowId, ct) → Task<MaintenanceWindow>
GetPageAsync(string? nextPageKey = null, ct) → Task<DynatracePage<MaintenanceWindowStub>>
ListAsync(ct) → IAsyncEnumerable<MaintenanceWindowStub>
UpdateAsync(MaintenanceWindow maintenanceWindow, ct) → Task<EntityShortRepresentation?>
ValidateAsync(MaintenanceWindow maintenanceWindow, ct) → Task
```

### `environment.ConfigurationV1.ManagementZones` — `ManagementZonesClient`

```text
DeleteAsync(string managementZoneId, ct) → Task
GetAsync(string managementZoneId, ct) → Task<ManagementZone>
GetPageAsync(int pageSize = 200, string? nextPageKey = null, ct) → Task<DynatracePage<EntityShortRepresentation>>
ListAsync(int pageSize = 200, ct) → IAsyncEnumerable<EntityShortRepresentation>
```

### `environment.ConfigurationV1.MetricEvents` — `MetricEventsClient`

```text
DeleteAsync(string metricEventId, ct) → Task
GetAsync(string metricEventId, ct) → Task<MetricEvent>
GetPageAsync(string? nextPageKey = null, ct) → Task<DynatracePage<EntityShortRepresentation>>
ListAsync(ct) → IAsyncEnumerable<EntityShortRepresentation>
```

### `environment.ConfigurationV1.Notifications` — `NotificationsClient`

```text
DeleteAsync(string notificationId, ct) → Task
GetAsync(string notificationId, ct) → Task<NotificationConfig>
GetPageAsync(string? nextPageKey = null, ct) → Task<DynatracePage<NotificationConfigStub>>
ListAsync(ct) → IAsyncEnumerable<NotificationConfigStub>
```

### `environment.ConfigurationV1.OneAgent` — `OneAgentClient`

```text
GetEnvironmentAutoUpdateAsync(ct) → Task<EnvironmentAutoUpdateConfig>
GetEnvironmentTechnologiesAsync(ct) → Task<TechMonitoringList>
GetHostAsync(string hostId, ct) → Task<HostConfig>
GetHostAutoUpdateAsync(string hostId, ct) → Task<HostAutoUpdateConfig>
GetHostGroupAsync(string hostGroupId, ct) → Task<OneAgentHostGroupConfig>
GetHostGroupAutoUpdateAsync(string hostGroupId, ct) → Task<HostGroupAutoUpdateConfig>
GetHostMonitoringAsync(string hostId, ct) → Task<MonitoringConfig>
GetHostTechnologiesAsync(string hostId, ct) → Task<TechMonitoringList>
IsValidEnvironmentAutoUpdateAsync(EnvironmentAutoUpdateConfig configuration, ct) → Task<bool>
IsValidHostAutoUpdateAsync(string hostId, HostAutoUpdateConfig configuration, ct) → Task<bool>
IsValidHostGroupAutoUpdateAsync(string hostGroupId, HostGroupAutoUpdateConfig configuration, ct) → Task<bool>
IsValidHostMonitoringAsync(string hostId, MonitoringConfig configuration, ct) → Task<bool>
UpdateEnvironmentAutoUpdateAsync(EnvironmentAutoUpdateConfig configuration, ct) → Task
UpdateHostAutoUpdateAsync(string hostId, HostAutoUpdateConfig configuration, ct) → Task
UpdateHostGroupAutoUpdateAsync(string hostGroupId, HostGroupAutoUpdateConfig configuration, ct) → Task
UpdateHostMonitoringAsync(string hostId, MonitoringConfig configuration, ct) → Task
```

### `environment.ConfigurationV1.Plugins` — `PluginsClient`

```text
DeleteAsync(string pluginId, ct) → Task
DeleteEndpointAsync(string pluginId, string endpointId, ct) → Task
GetPageAsync(string? nextPageKey = null, ct) → Task<DynatracePage<EntityShortRepresentation>>
ListAsync(ct) → IAsyncEnumerable<EntityShortRepresentation>
ListEndpointsAsync(string pluginId, ct) → IAsyncEnumerable<EntityShortRepresentation>
ListStatesAsync(string pluginId, ct) → IAsyncEnumerable<PluginState>
```

### `environment.ConfigurationV1.ProcessGroupAnomalyDetection` — `ProcessGroupAnomalyDetectionClient`

```text
DeleteAsync(string processGroupId, ct) → Task
GetAsync(string processGroupId, ct) → Task<AnomalyDetectionPG>
UpdateAsync(string processGroupId, AnomalyDetectionPG configuration, ct) → Task
ValidateAsync(string processGroupId, AnomalyDetectionPG configuration, ct) → Task
```

## Platform — `DynatracePlatformClient` (OAuth, `*.apps.dynatrace.com`)

### `platform.AppEngineRegistry` — `AppEngineRegistryClient`

```text
GetAppAsync(string appId, string? addFields = null, bool? latestAppVersion = null, ct) → Task<AppInfo>
GetAppManifestSchemaAsync(ct) → Task<JsonElement>
GetDefaultCspPropertiesAsync(ct) → Task<AppDefaultCsp>
InstallAppAsync(string bundleFilePath, ct) → Task<AppStub>
InstallAppAsync(Stream bundle, ct) → Task<AppStub>
InstallAppAsync(ReadOnlyMemory<byte> bundle, ct) → Task<AppStub>
ListAppsAsync(string? addFields = null, bool? includeDeactivated = null, bool? includeNonRunnable = null, bool? includeAllAppVersions = null, string? filter = null, ct) → Task<AppInfoList>
SearchActionsAsync(string? query = null, ct) → Task<SearchAppActionList>
UninstallAppAsync(string appId, ct) → Task
```

### `platform.DavisAnalyzers` — `DavisAnalyzersClient`

```text
ExecuteAsync(string analyzerName, JsonElement payload, int? timeoutSeconds = null, bool? enablePreview = null, ct) → Task<AnalyzerExecuteResult>
PollAsync(string analyzerName, string requestToken, int? timeoutSeconds = null, ct) → Task<AnalyzerPollResult>
```

### `platform.DavisCopilot` — `DavisCopilotClient`

```text
DocumentSearchAsync(JsonElement payload, ct) → Task<DocumentSearchResponse>
ExplainDqlQueryAsync(JsonElement payload, ct) → Task<Dql2NlResponse>
GenerateDqlQueryAsync(JsonElement payload, ct) → Task<Nl2DqlResponse>
ListSkillsAsync(ct) → Task<AvailableSkillsResponse>
SendConversationMessageAsync(JsonElement payload, ct) → Task<RecommenderResponse>
SendConversationMessageRawAsync(JsonElement payload, string accept = "application/x-ndjson", ct) → Task<DynatraceBinaryResponse>
SubmitConversationFeedbackAsync(JsonElement payload, ct) → Task
```

### `platform.GrailQueryAssistance` — `GrailQueryAssistanceClient`

```text
AutocompleteAsync(AutocompleteRequest request, ct) → Task<AutocompleteResponse>
ParseAsync(string query, string? locale = null, IReadOnlyDictionary<string, string>? queryOptions = null, string? timezone = null, string? clientContext = null, ct) → Task<DQLNode>
VerifyAsync(string query, bool? generateCanonicalQuery = null, string? locale = null, IReadOnlyDictionary<string, string>? queryOptions = null, string? timezone = null, string? clientContext = null, ct) → Task<VerifyResponse>
```

### `platform.GrailQueryExecution` — `GrailQueryExecutionClient`

```text
CancelAsync(string requestToken, string? enrich = null, string? clientContext = null, ct) → Task<QueryPollResponse?>
ExecuteAsync(QueryExecuteRequest request, ct) → Task<QueryStartResponse>
PollAsync(string requestToken, int? requestTimeoutMilliseconds = null, string? enrich = null, string? clientContext = null, ct) → Task<QueryPollResponse>
```

## Account Management — `DynatraceAccountClient` (OAuth, `api.dynatrace.com`)

### `account.Audits` — `AccountAuditsClient`

```text
ListAsync(AccountAuditQuery? query = null, ct) → Task<AuditsByAccount>
```

### `account.Environments.V1` — `AccountEnvironmentsV1Client`

```text
GetIpAllowlistAsync(string environmentId, ct) → Task<IpAllowlistConfig>
ListAsync(ct) → Task<AccountEnvironmentsWithZones>
SetIpAllowlistAsync(string environmentId, IpAllowlistConfig config, ct) → Task
```

### `account.Environments.V2` — `AccountEnvironmentsV2Client`

```text
ListClustersAsync(ct) → Task<AccountClustersResponse>
ListEnvironmentsAsync(ct) → Task<AccountEnvironmentsV2Response>
```

### `account.Iam.Groups` — `GroupsClient`

```text
CreateAsync(IEnumerable<GroupCreateRequest> groups, ct) → Task<IReadOnlyList<Group>>
DeleteAsync(string groupId, ct) → Task
GetMembersAsync(string groupId, ct) → Task<GroupMembers>
ListAsync(ct) → Task<GroupList>
UpdateAsync(string groupId, GroupUpdateRequest request, ct) → Task
```

### `account.Iam.Limits` — `LimitsClient`

```text
ListAsync(ct) → Task<AccountLimitsPage>
```

### `account.Iam.PlatformTokens` — `PlatformTokensClient`

```text
CreateAsync(string name, IEnumerable<string> scopes, string? expirationDate = null, ct) → Task<PlatformTokenSecret>
DeleteAsync(string tokenId, ct) → Task
GetPageAsync(string? searchTerm = null, string? status = null, int? page = null, int? size = null, ct) → Task<PlatformTokenPage>
SetExpirationDateAsync(string tokenId, string expirationDate, ct) → Task
SetStatusAsync(string tokenId, string status, ct) → Task
```

### `account.Iam.Policies` — `PoliciesClient`

```text
AddPolicyBindingsAsync(string levelType, string levelId, string policyId, PolicyBindingsCreateRequest request, ct) → Task
CreateAsync(string levelType, string levelId, PolicyCreateRequest request, ct) → Task<Policy>
DeleteAsync(string levelType, string levelId, string policyId, bool force = false, ct) → Task
GetAsync(string levelType, string levelId, string policyId, ct) → Task<Policy>
GetEffectivePermissionsAsync(string levelType, string levelId, string entityId, string entityType, IEnumerable<string>? services = null, int page = 1, int size = 100, ct) → Task<EffectivePermissions>
GetGroupPoliciesAsync(string levelType, string levelId, string groupId, ct) → Task<PolicyUuids>
GetPolicyBindingsAsync(string levelType, string levelId, string policyId, ct) → Task<PolicyBindings>
ListAggregateAsync(string levelType, string levelId, ct) → Task<PolicyOverviewList>
ListAsync(string levelType, string levelId, IEnumerable<string>? categories = null, string? name = null, ct) → Task<PolicyList>
ListBindingsAsync(string levelType, string levelId, ct) → Task<PolicyBindings>
SetGroupPoliciesAsync(string levelType, string levelId, string groupId, IEnumerable<string> policyIds, ct) → Task
UpdateAsync(string levelType, string levelId, string policyId, PolicyCreateRequest request, ct) → Task
```

### `account.Iam.ServiceUsers` — `ServiceUsersClient`

```text
CreateAsync(string name, string? description = null, ct) → Task<ServiceUser>
DeleteAsync(string userId, ct) → Task
GetAsync(string userId, ct) → Task<ServiceUser>
GetPageAsync(int? page = null, int? pageSize = null, string? pageKey = null, ct) → Task<ServiceUsersPage>
UpdateAsync(string userId, string? name = null, string? description = null, ct) → Task
```

### `account.Iam.Users` — `UsersClient`

```text
AddToGroupsAsync(string email, IEnumerable<string> groupIds, ct) → Task
CreateAsync(string email, ct) → Task<UserCreationResponse>
DeleteAsync(string email, ct) → Task
GetGroupsAsync(string email, ct) → Task<UserGroups>
ListAsync(bool includeServiceUsers = false, ct) → Task<UserList>
RemoveFromGroupsAsync(string email, IEnumerable<string> groupIds, ct) → Task
SetGroupsAsync(string email, IEnumerable<string> groupIds, ct) → Task
```

### `account.Notifications` — `AccountNotificationsClient`

```text
ListAsync(NotificationQuery? query = null, ct) → Task<NotificationList>
```

### `account.ReferenceData` — `ReferenceDataClient`

```text
ListAccountPermissionsAsync(ct) → Task<IReadOnlyList<AccountPermission>>
ListRegionsAsync(ct) → Task<IReadOnlyList<AccountRegion>>
ListTimeZonesAsync(ct) → Task<IReadOnlyList<AccountTimeZone>>
```

### `account.Settings` — `AccountSettingsClient`

```text
AddCostCentersAsync(FieldValuesRequest request, ct) → Task
AddCostCentersAsync(IEnumerable<string> keys, ct) → Task
AddProductsAsync(FieldValuesRequest request, ct) → Task
AddProductsAsync(IEnumerable<string> keys, ct) → Task
DeleteCostCenterAsync(string key, ct) → Task
DeleteProductAsync(string key, ct) → Task
ListCostCentersAsync(int? page = null, int? pageSize = null, ct) → Task<FieldValuesPage>
ListProductsAsync(int? page = null, int? pageSize = null, ct) → Task<FieldValuesPage>
ReplaceCostCentersAsync(FieldValuesRequest request, ct) → Task
ReplaceCostCentersAsync(IEnumerable<string> keys, ct) → Task
ReplaceProductsAsync(FieldValuesRequest request, ct) → Task
ReplaceProductsAsync(IEnumerable<string> keys, ct) → Task
```

### `account.Subscriptions.V1.CostAllocation` — `CostAllocationClient`

```text
GetAsync(string subscriptionId, CostAllocationQuery? query = null, ct) → Task<CostAllocationResponse>
```

### `account.Subscriptions.V1.RateCards` — `RateCardsClient`

```text
ListAsync(ct) → Task<IReadOnlyList<RateCard>>
```

### `account.Subscriptions.V2` — `SubscriptionsV2Client`

```text
GetAsync(string subscriptionId, ct) → Task<SubscriptionDetail>
GetCostAsync(string subscriptionId, IEnumerable<string>? environmentIds = null, IEnumerable<string>? capabilityKeys = null, IEnumerable<string>? clusterIds = null, ct) → Task<SubscriptionCostResponse>
GetEnvironmentCostAsync(string subscriptionId, DynatraceTime startTime, DynatraceTime endTime, IEnumerable<string>? environmentIds = null, IEnumerable<string>? capabilityKeys = null, ct) → Task<SubscriptionEnvironmentCostResponse>
GetEnvironmentUsageAsync(string subscriptionId, DynatraceTime startTime, DynatraceTime endTime, IEnumerable<string>? environmentIds = null, IEnumerable<string>? capabilityKeys = null, ct) → Task<SubscriptionEnvironmentUsageResponse>
GetForecastAsync(ct) → Task<SubscriptionForecast>
GetUsageAsync(string subscriptionId, IEnumerable<string>? environmentIds = null, IEnumerable<string>? capabilityKeys = null, IEnumerable<string>? clusterIds = null, ct) → Task<SubscriptionUsageResponse>
ListAsync(ct) → Task<IReadOnlyList<SubscriptionSummary>>
ListEventsAsync(DynatraceTime? startTime = null, DynatraceTime? endTime = null, string? eventType = null, ct) → Task<IReadOnlyList<SubscriptionEvent>>
```

### `account.Subscriptions.V3` — `SubscriptionsV3Client`

```text
GetEnvironmentCostAsync(string subscriptionId, EnvironmentSubscriptionQuery query, ct) → Task<EnvironmentCostResponse>
GetEnvironmentUsageAsync(string subscriptionId, EnvironmentSubscriptionQuery query, ct) → Task<EnvironmentUsageResponse>
```

