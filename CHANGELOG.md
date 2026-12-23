# SAS Viya Monitoring for Kubernetes
## 1.2.59
* **Overall**
  * [FEATURE] A new [sample](samples/dedicated-nodes/README.md) demonstrates how to direct one, some, or all of the metric-monitoring and log-monitoring 
 components to specific Kubernetes nodes or node pools.
  * [CHANGE] The [Azure deployment sample](samples/azure-deployment/README.md) now uses the auto-generation of StorageClass
references (`AUTOGENERATE_STORAGECLASS`, `STORAGECLASS`) instead of hard-coded
references to the `azuredisk-v4m` StorageClass. Any existing StorageClass can be used.
The `generic-base` sample `user.env` now lists the StorageClass auto-generation options. (Fixes #915)
  * [CHANGE] The [Azure deployment sample](samples/azure-deployment/README.md) now uses Contour instead of the deprecated
ingress-nginx and auto-generates the HTTPProxy resources for the web applications
(`AUTOGENERATE_INGRESS=true`, `INGRESS_TYPE=contour`). The ingress-nginx-specific
Ingress definitions and the user values files that are no longer needed have been
removed from the sample. (Fixes #921) 
  * [CHANGE] Clarified the warning for backend TLS certificates predating SAN support: the failure
it describes only applies to Gateway API's `BackendTLSPolicy`, not default Contour or ingress-nginx
configurations, which don't validate backend certificates.
* **Logging**
  * [UPGRADE] OpenSearch upgraded from 3.8.0 to 3.10.1
  * [UPGRADE] OpenSearch Dashboards upgraded from 3.8.0 to 3.10.0
  * [UPGRADE] OpenSearch Helm chart upgraded from 3.8.0 to 3.11.0
  * [UPGRADE] OpenSearch Dashboards Helm chart upgraded from 3.8.0 to 3.10.0
  * [UPGRADE] Fluent Bit upgraded from 5.1.2 to 5.2.1
  * [UPGRADE] Fluent Bit Helm chart upgraded from 0.58.2 to 0.59.0
  * [UPGRADE] Elasticsearch Exporter Helm chart upgraded from 7.4.0 to 8.3.0
  * [UPGRADE] OpenSearch Grafana datasource has been upgraded from 2.34.7 to 2.34.9

## Version 1.2.58 (04DEC2026) 
* **Tracing**
> [!IMPORTANT]
> * [BREAKING CHANGE] `monitoring/values-tempo.yaml` was updated for the Tempo 3.x configuration
schema: `global_overrides` is now `overrides.defaults.ingestion`, `ingester.max_block_duration` moves
under `liveStore`, and the `compactor` block was removed (retention is still enforced via the
existing top-level `retention` setting). `ingester.flush_all_on_shutdown` and `ingester.lifecycler`
have no `liveStore` equivalent and must simply be dropped. If you supply a custom Tempo values file
(`TEMPO_USER_YAML`) that sets any of the legacy keys, those settings will silently no longer take
effect; update them per the above.
  * [UPGRADE] Tempo upgraded from 2.10.7 to 3.1.1
  * [UPGRADE] Tempo Helm chart upgraded from 2.2.3 to 3.2.1
  * [CHANGE] Removed the `searchEnabled` setting from `monitoring/values-tempo.yaml`; Tempo removed
this flag and search has been enabled by default.
* **Logging**
  * [CHANGE] CPU resource requests for OpenSearch pods lowered to '500m' to ease intial
pod scheduling.  This will not have any impact on performance unless the underlying
Kubernetes nodes are subject to CPU contention.  If these pods are regularly throttled
due to CPU contention for extended periods of time, you may want to revert to the
original higher '1000m' (1 CPU) setting in your USER_DIR/logging/user-values-opensearch.yaml file.
* **Metrics**
  * [FIX] Fixed an edge-case issue related to the TLS configuration of the
 Prometheus resource when upgrading a deployment originally deployed with
 very early versions of Helm 3 (prior to Helm 3.6.3) with Helm 4.
  * [UPGRADE] Kube-Prometheus Stack Helm chart has been upgraded from 88.2.0 to 94.3.0
  * [UPGRADE] Grafana Helm Chart (for OpenShift deployments) has been upgraded from 12.10.4 to 14.7.0
  * [UPGRADE] Alertmanager has been upgraded from 0.33.1 to 0.35.1
  * [UPGRADE] The Admission Webhook certificate generator (kube-webhook-certgen) has been upgraded from 1.8.2 to 1.11.1
  * [UPGRADE] The config-reloader has been upgraded from 0.93.0 to 0.95.2
  * [UPGRADE] Grafana has been upgraded from 13.0.3 to 13.3.2
  * [UPGRADE] The k8s-sidecar has been upgraded from 2.10.1 to 2.14.3
  * [UPGRADE] Kube-State-Metrics has been upgraded from 2.19.1 to 2.20.0
  * [UPGRADE] Prometheus has been upgraded from 3.13.2 to 3.16.0
  * [UPGRADE] Prometheus Operator has been upgraded from 0.93.0 to 0.95.2
  * [UPGRADE] Prometheus Pushgateway Helm chart has been upgraded from 3.7.0 to 3.11.1
  * [UPGRADE] Prometheus Pushgateway has been upgraded from 1.11.3 to 1.11.5
  * [UPGRADE] Prometheus Node Exporter has been upgraded from 1.12.1 to 1.13.1
  * [UPGRADE] Kube-rbac-proxy has been upgraded from 0.22.1 to 0.23.1
  * [UPGRADE] OpenSearch Grafana datasource has been upgraded from 2.34.3 to 2.34.7

## Version 1.2.57 (19NOV2026)
* **Overall**
  * [FEATURE] Support for the [Kubernetes Gateway API](https://gateway-api.sigs.k8s.io/) has been added.
This includes a new [sample](samples/gateway-api/README.md) for manually configuring Gateway API resources,
as well as auto-generation support: set the environment variable `INGRESS_TYPE` to `gateway-api`, along
with `AUTOGENERATE_INGRESS=true` and `BASE_DOMAIN`. A compatible Gateway API implementation, `GatewayClass`,
and `Gateway` must already exist in the cluster, identified via the new `GATEWAY_CLASS_NAME`,
`GATEWAY_NAME`, and `GATEWAY_NAMESPACE` environment variables. Both host-based and path-based routing
are supported. This project requires Gateway API v1.5.0 or later.
* **Logging**  
  * [CHANGE] Improved handling of log messages from Vault
* **Metrics**
  * [FEATURE] Support for collecting and reporting on metrics from Vault has been added. This
includes a new ServiceMonitor (sas-vault-server) and a new Grafana dashboards (Vault/Overview).
To disable deployment of the new dashboard, set the environment variable VAULT_DASH to to false
prior to running the deployment scripts.

## Version 1.2.56 (06NOV2026)
* **Metrics**
  * [FIX] A bug which prevented the auto-generation of storage class customization when
the auto-generation of Contour-based access was also enabled has been fixed.
  * [FIX] The SAS Arke, SAS Micro Analytic Service (MAS) and PostgreSQL Details (pgmonitor)
Grafana dashboards now use the dashboard's datasource variable instead of a hard-coded
reference to a datasource named "Prometheus".  This allows these dashboards to work when
the default Prometheus datasource is not the one containing SAS Viya Monitoring metrics.
* **Logging**
  * [CHANGE] Additional fields from JSON-formatted log messages emitted from
RabbitMQ are now captured. The `domain` and `pid` values are now stored as
`properties.domain` and `properties.process_pid` within the OpenSearch indexes.

## Version 1.2.55 (02OCT2026)
* **Overall**
> [!IMPORTANT]
> * [ANNOUNCEMENT] Helm 3 has reached [end-of-life](https://helm.sh/blog/helm-v3-end-of-life/) and
users are strongly encouraged to move to [Helm 4](https://github.com/helm/helm/releases) as soon as
possible. Our project added support for Helm 4 in May and it will become ***required*** in the coming months.
* **Metrics**
> [!IMPORTANT]
>  * [BREAKING CHANGE] Due to the enhanced security provided by the security changes described below, enabling
browser access to Prometheus now requires setting an additional environment variable.  Please review
the details of the new security configuration below.  It is important to understand that enabling browser
access to the Prometheus web application requires disabling this new enhanced security configuration.  If
you are comfortable with that, you must now set the new `RBAC_PROXY_ENABLE` environment variable to `false`
in addition to defining the Prometheus-related ingress information required in the past.
  * [SECURITY] Prior to this update, Kube State Metrics (KSM), Node Exporter, and Prometheus previously exposed
cluster-wide resource state and infrastructure metrics, including pod labels used to identify per-user SAS job
activity, over unauthenticated endpoints reachable by any pod in the cluster.  All three applications are now
fronted by a `kube-rbac-proxy` sidecar enforcing Kubernetes RBAC and bound to localhost only.  With this change,
Prometheus scrapes metrics from the other two applications using its existing ServiceAccount token, with no
certificate management required.  This new functionality is controlled by the new `RBAC_PROXY_ENABLE` environment
variable which is set to `true` by default.  The `kube-rbac-proxy` sidecar is now the only source of transport
encryption for KSM and Node Exporter.  Setting `RBAC_PROXY_ENABLE` to `false` makes their metrics available over
plain, unauthenticated HTTP.  Node Exporter previously supported its own native TLS independent of RBAC/auth;
that capability has been retired in favor of the `kube-rbac-proxy` sidecar.
* **Logging**
  * [FIX] Only attempt to delete an unneeded `v4m-logging-root-proxy` HTTPProxy resource if the
CRD (httpproxies.projectcontour.io) is installed
  * [CHANGE] As part of the upgrade to OpenSearch Dashboards 3.8.0 (see below),
the CPU resource limit for the OpenSearch Dashboards pod was increased to 1 CPU.
This addresses a persistent problem which had caused the application to fail to
load consistently.  Note that this is an upper limit and the pod will generally
need/use far less during normal operation.
  * [UPGRADE] OpenSearch and OpenSearch Dashboards upgraded from 3.6.0 to 3.8.0
  * [UPGRADE] OpenSearch Helm chart upgraded from 3.6.0 to 3.8.0
  * [UPGRADE] OpenSearch Dashboards Helm chart upgraded from 3.6.0 to 3.8.0
  * [UPGRADE] Fluent Bit upgraded from 5.0.7 to 5.1.2
  * [UPGRADE] Fluent Bit Helm chart upgraded from 0.57.7 to 0.58.2
  * [UPGRADE] Elasticsearch Exporter upgraded from 1.10.0 to 1.11.0
  * [UPGRADE] Elasticsearch Exporter Helm chart upgraded from 7.2.1 to 7.4.0

## Version 1.2.54 (04SEP2026)
* **Overall**
  * [CHORE] Refactor Helm Chart version checking/reporting
* **Metrics**
  * [UPGRADE] Kube-Prometheus Stack Helm chart has been upgraded from 85.1.3 to 88.2.0
  * [UPGRADE] Grafana Helm Chart (for OpenShift deployments) has been upgraded from 12.3.3 to 12.10.4
  * [UPGRADE] Alertmanager has been upgraded from 0.32.1 to 0.33.1
  * [UPGRADE] The config-reloader has been upgraded from 0.90.1 to 0.93.0
  * [UPGRADE] Grafana has been upgraded from 13.0.1 to 13.0.3
  * [UPGRADE] The k8s-sidecar has been upgraded from 2.7.3 to 2.10.1
  * [UPGRADE] Node-Exporter has been upgraded from 1.11.1 to 1.12.1
  * [UPGRADE] Prometheus has been upgraded from 3.11.3 to 3.13.2
  * [UPGRADE] Prometheus Operator has been upgraded from 0.90.1 to 0.93.0
  * [UPGRADE] Prometheus Pushgateway Helm chart has been upgraded from 3.6.0 to 3.7.0
  * [UPGRADE] Prometheus Pushgateway has been upgraded from 1.11.2 to 1.11.3
  * [UPGRADE] OpenSearch Data Source Plugin for Grafana upgraded from 2.33.1 to 2.34.3
  * [FIX] Corrected an issue which prevented metrics from being available in Grafana when path-based
routing using Contour was configured automatically.  (Fixes #882)
  * [FIX] Corrected Alertmanager URL when `ALERTMANAGER_PATH` is set and path-based routing using Contour
is configured automatically
* **Logging**
  * [FIX] The `v4m-logging-root-proxy` HTTPProxy resource is only created in appropriate scenarios
(i.e. auto-generated path-based routing using Contour) and any existing instance of this resource
is deleted if found in other deployment scenarios (where it is not needed)

## Version 1.2.53 (07AUG2026)
* **Overall**
  * [ANNOUNCEMENT] With this release, the project supports deployment onto IPv6-only Kubernetes clusters.
To enable IPv6 configuration, set the environment variable `IPV6_ENABLE` to ***true***, preferably in
the `$USER_DIR/user.env` file, prior to running the deployment scripts.
  * [CHORE] Logic related to semantic versioning processing was refactored to
handle things more consistently across the project
* **Logging**
  * [FEATURE] A new OpenSearch Index Management policy is now deployed to roll-off audit information stored
  in the `security-auditlog-*` indexes after 90 days.  The retention period can be changed from the default
  90 days by setting the `OS_SECAUDIT_RETENTION_PERIOD` environment variable prior to running the deployment
  script.  Deploying this policy is ***optional***; to disable it, set the environment variable
 `OS_SECAUDIT_RETENTION_POLICY_ENABLE` to ***false*** before running the deployment script.  When the policy
  id disabled, these audit indexes are kept indefinitely.
  * [CHANGE] The configuration of all of the OpenSearch Index Management policies included in the project have
  been adjusted to increase the reliability of the data roll-off process.  Prior to this change, three retries
  within a narrow ~15 minute window were attempted to delete obsolete data.  With this change, up to ten attempts,
  spaced exponentially, over an ~18 hour window will be made.  This should help ensure obsolete data can be
  deleted even if OpenSearch experiences periods of very heavy activity that prevent the clean-up activity
  from being completed initially.
    * NOTE: For *existing* deployments, you will need to delete the existing Index Management policies
  (via OpenSearch Dashboards) prior to re-deploying the log monitoring stack to pick up this change.
  Existing policy definitions are *never* updated during an upgrade-in-place.
  * [CHANGE] The OpenSearch Index Management policies included in the project are now retroactively applied
  during the deployment process to all *existing* indexes that match the policy's pattern that do *not*
  already have a policy applied.  This ensures no matching indexes are left unmanaged.
  * [CHANGE] Various settings within Fluent Bit, OpenSearch and OpenSearch Dashboards were
adjusted to allow deployment on clusters using IPv6 as well as those using IPv4.
* **Metrics**
  * [CHANGE] As part of validating support for deploying onto IPv6-only Kubernetes clusters, the
PodMonitor resource definitions were reviewed and, in three cases, updated to ensure metrics are
properly scrapped when pods are assigned either IPv4 or IPv6 addresses.
* **Tracing**
  * [UPGRADE] Tempo upgraded from 2.9.0 to 2.10.7
  * [UPGRADE] Tempo Helm chart upgraded from 1.24.1 to 2.2.3

## Version 1.2.52 (07JUL2026)
* **Metrics**
  * [SECURITY] Upgraded to Kube-State Metrics 2.19.1 to address several security
vulnerabilities scored as high or critical.

## Version 1.2.51 (02JUL2026)
* **Logging**
  * [FIX] (Re-)Initialized temporary response files between API calls
  * [UPGRADE] OpenSearch and OpenSearch Dashboards upgraded from 3.4.0 to 3.6.0
  * [UPGRADE] OpenSearch Helm chart upgraded from 3.4.0 to 3.6.0
  * [UPGRADE] OpenSearch Dashboards Helm chart upgraded from 3.4.0 to 3.6.0
  * [UPGRADE] Fluent Bit upgraded from 4.2.3 to 5.0.7
  * [UPGRADE] Fluent Bit Helm chart upgraded from 0.56.0 to 0.57.7

## Version 1.2.50 (05JUN2026)
* **Overall**
> [!IMPORTANT]
>  * [BREAKING CHANGE] The minimum required version of `yq` has been updated to version
4.45.1 (released 11JAN2026) or newer of the
[Golang-based (Mike Farah) version of `yq`](https://github.com/mikefarah/yq).
  * [CHANGE] Provide additional debugging information in `show_app_url.sh` output
for Contour-related problems
  * [FIX] Added `--server-side=true` to Helm 4 options to enable upgrades of Helm releases originally
deployed using Helm 3.  As noted below, an upgrade-in-place will overwrite post-deployments changes
implemented with `kubectl patch` commands.  Therefore, if you have made such changes, you should
(re)implement these changes via the appropriate Helm user-values yaml file *prior* to the update (if
possible) or re-apply the patches manually *after* the upgrade.
* **Tracing**
  * [FIX] Tempo now deploys correctly on OpenShift. A custom Security Context
    Constraint (SCC) `v4m-tempo` is created and bound to the Tempo service account
    during deployment, allowing Tempo to run as its image-defined user rather than
    the random namespace UID assigned by OpenShift's default `restricted` SCC. The
    random UID lacked write access to `/var/tempo`, preventing Tempo from
    initializing its trace store and WAL.
  * [FIX] The OpenShift-specific Tempo values file (`monitoring/openshift/tempo-values.yaml`)
    is applied during deployment for OpenShift specific overrides. It is now included in the Helm install
    and sets `securityContext: null` to prevent the chart from injecting a fixed
    `runAsUser` that OpenShift's admission controller would reject.
* **Metrics**
  * [UPGRADE] Kube-Prometheus Stack Helm chart has been upgraded from 81.5.2 to 85.1.3
  * [UPGRADE] Grafana Helm Chart (for OpenShift deployments) has been upgraded fom 11.0.1 to 12.3.3
  * [UPGRADE] Alertmanager has been upgraded from 0.31.0 to 0.32.1
  * [UPGRADE] The config-reloader has been upgraded from 0.88.1 to 0.90.1
  * [UPGRADE] Grafana has been upgraded from 12.3.2 to 13.0.1 (security patch)
  * [UPGRADE] The k8s-sidecar has been upgraded from 2.5.0 to 2.7.3
  * [UPGRADE] Node-Exporter has been upgraded from 1.10.2 to 1.11.1 (now uses distroless image)
  * [UPGRADE] Prometheus has been upgraded from 3.9.1 to 3.11.3 (now uses distroless image)
  * [UPGRADE] Prometheus Operator has been upgraded from 0.88.1 to 0.90.1
  * [UPGRADE] Admission Webhook upgraded from 1.7.4 to 1.8.2

## Version 1.2.49 (08MAY2026)
* **Overall**
  * [CHANGE] Support for Helm 4.x has been added.  As part of this change, the `--force-conflicts` option
will be used when deploying using Helm 4.x.  During an update-in-place, this can overwrite some
post-deployment changes to Kubernetes resources implemented with `kubectl patch` commands.  If you have
made such changes, you should implement these changes via the appropriate Helm user-values yaml file
*prior* to the update (if possible) or re-apply the patches manually *after* the upgrade.
  * [TASK] The various user-values yaml and user.env files included in the project repository, including
those in the *samples* sub-directories, were reviewed and validated with obsolete values removed.
  * [TASK] Documentation links in the various markdown files within the project reposistory were reviewed
and revised to eliminate the use of version-specific pointers when not appropriate.
* **Metrics**
  * [FIX] The `CAS Memory Usage High` sample alert now uses `container_memory_working_set_bytes`
    summed across all CAS server pods (controller, backup controller, and workers) instead of
    `cas_node_mem_size_bytes - cas_node_mem_free_bytes`, which reported node/VM physical memory
    rather than actual CAS memory consumption
* **Tracing**
  * [CHANGE] Fluent Bit tracing configuration updated to improve reliability and performance:
    increased input buffer sizes, enabled gzip compression on output, set retry limit to 5,
    added worker threads, and configured connection/IO timeouts
  * [CHANGE] Tempo ingester configured with flush_all_on_shutdown to prevent trace data loss
    on restart, reduced max_block_duration to 5m to lower memory pressure, and set
    replication_factor to 1 for single-instance deployments; compactor block_retention
    aligned to 24h to match retention setting
  * [CHANGE] Tempo datasource for Grafana is now provisioned via the datasource sidecar mechanism
    (ConfigMap with grafana_datasource=1 label) consistent with how other datasources are handled,
    rather than being passed as a Helm values overlay
  * [CHANGE] Removed Grafana feature toggles tempoSearch and tempoBackendSearch as they are no
    longer needed in the current Grafana version
  * [CHANGE] OpenShift deployments now use the standard values-tempo.yaml instead of a separate
    OpenShift-specific file
  * [CHANGE] Tempo metricsGenerator remoteWriteUrl now resolved dynamically from MON_NS at
    deploy time rather than being hardcoded to the monitoring namespace

## Version 1.2.48 (03APR2026)
* **Overall**
  * [CHANGE] The [Contributor Agreement](ContributorAgreement.txt) has been revised to clarify
the need to sign-off on contributions and to disclose the use of generative AI in their creation.
  * [CHANGE] Support for Kubernetes 1.26 has been dropped
* **Logging**
  * [UPGRADE] OpenSearch and OpenSearch Dashboards upgraded from 2.19.4 to 3.4.0
  * [UPGRADE] OpenSearch Helm chart upgraded from 2.36.0 to 3.4.0
  * [UPGRADE] OpenSearch Dashboards Helm chart upgraded from 2.32.0 to 3.4.0
  * [UPGRADE] Fluent Bit upgraded from 4.2.0 to 4.2.3
  * [UPGRADE] Fluent Bit Helm chart upgraded from 0.54.0 to 0.56.0
  * [UPGRADE] Elasticsearch Exporer upgraded from 1.9.0 to 1.10.0
  * [UPGRADE] Elasticsearch Exporer Helm chart upgraded from 7.0.0 to 7.2.1
  * [UPGRADE] OpenSearch Data Source Plugin to Grafana upgraded from 2.32.4 to 2.32.6


## Version 1.2.47 (06MAR2026)
* **Overall**
  * [ANNOUNCEMENT] All development work on the Ingress NGINX project, *including bug fixes and
security updates*, is expected to end by the end of March 2026.  For information,
see [Ingress NGINX Retirement: What You Need to Know](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/).
While existing deployments will continue to function and new deployments are possible,
continued use of the ingress-nginx ingress controller poses security risks.  **SAS Viya Monitoring for
Kubernetes recommends moving to Contour as the replacement ingress controller.**
  * [DEPRECATION] The existing [ingress sample](samples/ingress/README.md) focused on using
ingress-nginx is now **deprecated**.  Users can refer to [the Contour sample](samples/contour/README.md)
for information on manually configuring Contour as the ingress controller.
  * [FEATURE] The auto-generation of ingress configurations now supports Contour (in addition to
the existing support for ingress-nginx).  To enable ingress via Contour, set the environment
variable `INGRESS_TYPE` to `contour`. To use ingress-nginx, set `INGRESS_TYPE` to `ingress-nginx`.
Setting the environment variable `AUTOGENERATE_INGRESS` to 'true' and providing a value for
the environment variable `BASE_DOMAIN` are also required.  As with ingress-nginx, support for
both host-based and path-based routing are supported with Contour as well.  A new option for
how the Kubernetes Secret resources, used to hold the ingress TLS certs, are handled is available.
See the
[Configure Ingress Access to Web Applications](https://documentation.sas.com/?softwareId=obsrv&softwareVersion=prod&docsetId=obsrvdply&docsetTarget=n0auhd4hutsf7xn169hfvriysz4e.htm#n0jiph3lcb5rmsn1g71be3cesmo8)
topic within the Help Center documentation for further information.
* **Metrics**
  * [FEATURE] New PodMonitor resources are deployed to enable the collection
of metrics from Contour if it is detected on the Kubernetes cluster during the
deployment process.
  * [FEATURE] Two Grafana dashboards focused on Contour and Envoy metrics are now deployed
if Contour is detected on the Kubernetes cluster during the deployment process.
  * [CHANGE] Following the migration of the Grafana and Tempo Helm charts to the
[Grafana Community Kubernetes Helm Charts project](https://github.com/grafana-community/helm-charts),
our project now deploys these charts from that project's repository.
  * [CHANGE] Following the retirement of the ingress-nginx maintained variant of the
`kube-webhook-certgen`, the Prometheus Community Helm charts
[moved to a new actively maintained replacement](https://github.com/prometheus-community/helm-charts/pull/6407).
Therefore, our project, in turn, now deploys the component from this new source as well.
  * [UPGRADE] Kube-Prometheus Stack Helm chart has been upgraded from 78.4.0 to  81.5.2
  * [UPGRADE] Grafana Helm Chart (for OpenShift deployments) has been upgraded fom 9.4.5 to 11.0.1
  * [UPGRADE] Prometheus Pushgateway Helm chart has been upgraded from 3.4.1 to 3.6.0
  * [UPGRADE] Alertmanager has been upgraded from 0.28.1 to 0.31.0
  * [UPGRADE] The config-reloader has been upgraded from 0.86.1 to 0.88.1
  * [UPGRADE] Grafana has been upgraded from 12.2.0 to 12.3.2
  * [UPGRADE] The k8s-sidecar has been upgraded from 1.30.9 to 2.5.0
  * [UPGRADE] Kube-State-Metrics has been upgraded from 2.17.0 to 2.18.0
  * [UPGRADE] Node-Exporter has been upgraded from 1.9.1 to 1.10.2
  * [UPGRADE] Prometheus has been upgraded from 3.7.1 to 3.9.1
  * [UPGRADE] Prometheus Pushgateway has been upgraded from 1.11.1 to 1.11.2
  * [UPGRADE] Prometheus Operator has been upgraded from 0.86.1 to 0.88.1
  * [UPGRADE] OpenSearch Data Source Plugin to Grafana upgraded from 2.31.1 to 2.32.4
* **Logging**
  * [CHANGE] Improve handling of Envoy (Contour) log messages


## Version 1.2.46 (06FEB2026)
* **Overall**
  * [FEATURE] A new sample demonstrates how to use Contour HTTPProxy resources to
 provide access to the web applications, such as OpenSearch Dashboards and Grafana,
 deployed as part of this project.  Refer to the [Contour Sample README](samples/contour)
 for more information.
* **Logging**
  * [FEATURE] A new script, `setup-airgap` automates many of the setup preparations needed prior
to deploying into an airgap environment. This setup includes populating the container registry
(with both images and helm charts) and downloading the necessary files (e.g. CRDs and Grafana
plugin files) into the appropriate sub-directories in the `$USER_DIR` directory. The location
of the private container registry and the associated credentials need to be identified by
setting the environment variables `AIRGAP_REGISTRY`, `AIRGAP_REGISTRY_USERNAME`, and
`AIRGAP_REGISTRY_PASSWORD` prior to running the script, preferably in the `$USER_DIR/user.env`
file. Refer to the [Prepare to Deploy SAS Viya Monitoring for Kubernetes in an Air Gap Environment](https://documentation.sas.com/?softwareId=obsrv&softwareVersion=prod&docsetId=obsrvdply&docsetTarget=n0auhd4hutsf7xn169hfvriysz4e.htm#n0grd8g2pkfglin12bzm3g1oik2p) documentation for more info.
  * [FIX] The `logging/bin/onboard.sh` script no longer fails when the `-p` parameter is set
* **Metrics**
  * [FEATURE] Support for automatically defining SMTP server configuration (permitting Grafana
to send e-mails) has been extended to OpenShift clusters
  * [FEATURE] Support for deploying Grafana alerts defined in files from the $USER_DIR/monitoring/alerting
sub-directory has been extended to OpenShift clusters
  * [FIX] Corrected behavior on non-OpenShift clusters which had inappropriately required a Kubernetes
Secret resource be created when automatically defining the SMTP server configuration
  * [FEATURE] The getlogs.py script now supports returning more than 10000 logs from a single query
  * [FEATURE] Log results from getlogs.py can now be sorted by any text-based field value

## Version 1.2.45 (16DEC2025)
* **Overall**
  * [CHANGE] Use with Kubernetes versions prior to 1.26 produces a WARNING message
  * [CHANGE] Drop support for OpenShift 4.12; the minimum supported version of OpenShift is now 4.14
* **Logging**
  * [UPGRADE] OpenSearch and OpenSearch Dashboards upgraded from 2.19.3 to 2.19.4
  * [UPGRADE] OpenSearch Helm chart upgraded from 2.35.0 to 2.36.0
  * [UPGRADE] OpenSearch Dashboards Helm chart upgraded from 2.31.0 to 2.32.0
  * [UPGRADE] Fluent Bit upgraded from 4.0.8 to 4.2.0
  * [UPGRADE] Fluent Bit Helm chart upgraded from 0.52.0 to 0.54.0
  * [UPGRADE] Elasticsearch Exporer Helm chart upgraded from 6.7.2 to 7.0.0
  * [UPGRADE] OpenSearch Data Source Plugin to Grafana upgraded from 2.31.1 to 2.32.1
* **Tracing**
  * [UPGRADE] Upgraded Tempo from 2.7.0 to 2.9.0
  * [UPGRADE] Upgraded Tempo Helm chart from 1.18.1 to 1.24.1


## Version 1.2.44 (18NOV2025)
* **Metrics**
  * [UPGRADE] Kube-Prometheus Stack Helm chart has been upgraded from 75.15.0 to 78.4.0
  * [UPGRADE] Grafana Helm Chart (for OpenShift deployments) has been upgraded fom 9.3.0 to 9.4.5.
  * [UPGRADE] Prometheus Pushgateway Helm chart has been upgraded from 3.4.0 to 3.4.1.
  * [UPGRADE] The config-reloader has been upgraded from 0.83.0 to 0.86.1.
  * [UPGRADE] Grafana has been upgraded from 12.1.0 to 12.2.0.
  * [UPGRADE] The k8s-sidecar has been upgraded from 1.30.3 to 1.30.9.
  * [UPGRADE] Kube-State-Metrics has been upgraded from 2.16.0 to 2.17.0.
  * [UPGRADE] Prometheus has been upgraded from 3.5.0 to 3.7.1.
  * [UPGRADE] Prometheus Operator has been upgraded from 0.83.0 to 0.86.1.
  * [UPGRADE] OpenSearch Data Source Plugin to Grafana upgraded from 2.29.1 to 2.31.1
* **Logging**
  * [FIX] Log messages from Alertmanger pod redirected to OpenSearch viya_ops-* (rather than viya_logs-*) index
  * [CHANGE] All OpenShift-specific scripts now fail when run on non-OpenShift clusters


## Version 1.2.43 (10OCT2025)
* **Metrics**
  * [FEATURE] A new sample demonstrates how to extend SAS Viya Monitoring
for Kubernetes to monitor the SingleStore instance that is embedded within
SAS SpeedyStore.  This allows administrators to monitor their SingleStore
cluster using the same Grafana instance that they use to monitor the rest
of their SAS Viya deployment.  Refer to the [SAS SpeedyStore Sample README](samples/speedystore)
for more information.
* **Logging**
  * [CHANGE] We have changed how we handle defining extra volumes for the Fluent Bit log collecting pods.
This change should be transparent to virtually all users.  However, if you define additional volumes for
these pods, you will need to update your configuration to eliminate references to certain default volumes.
Refer to the updated [samples/generic-base/logging/user-values-fluent-bit-opensearch.yaml](samples/generic-base/logging/user-values-fluent-bit-opensearch.yaml)
file for details and adjust the contents of your `$USER_DIR/logging/user-values-fluent-bit-opensearch.yaml`
file accordingly.


## Version 1.2.42 (16SEP2025)
* **Logging**
  * [FIX] Corrected handling of unavailable API endpoint in deploy_opensearch_content.sh
  * [FIX] Log messages from Prometheus Operator pod redirected to OpenSearch viya_ops-* (rather than viya_logs-*) index
  * [UPGRADE] OpenSearch and OpenSearch Dashboards upgraded from 2.19.2 to 2.19.3
  * [UPGRADE] OpenSearch Helm chart upgraded from 2.34.0 to 2.35.0.
  * [UPGRADE] OpenSearch Dashboards Helm chart upgraded from 2.30.0 to 2.31.0
  * [UPGRADE] Fluent Bit upgraded from 4.0.2 to 4.0.8
  * [UPGRADE] Fluent Bit Helm chart upgraded from 0.49.0 to 0.52.0
  * [UPGRADE] Elasticsearch Exporer Helm chart upgraded from 6.7.2 to 7.0.0
  * [UPGRADE] OpenSearch Data Source Plugin to Grafana upgraded from 2.28.0 to 2.29.1

* **Metrics**
  * [FEATURE] Automatically define the SMTP server configuration to permit Grafana to send e-mails.
If enabled (by setting `AUTOGENERATE_SMTP` to 'true'), this optional feature allows admins to define
email-based contact points for alerts. Users need to provide connection information via the environment
variables: `SMTP_SERVER, SMTP_PORT`, `SMTP_FROM_ADDRESS` and `SMTP_FROM_NAME`.  See [Configure Email Settings for Grafana Alerts](https://documentation.sas.com/doc/en/obsrvcdc/v_003/obsrvdply/n0auhd4hutsf7xn169hfvriysz4e.htm#p1fql9ekyxckamn1jtlujeauhy72)
for more information.
  * [CHANGE] The Grafana alerts targeting SAS Viya that previously were provided by default have been moved
to the samples directory. Given the variability of SAS Viya environments, these alerts are now optional.
They can be copied to USER_DIR/monitoring/alerting and customized to fit the SAS Viya environment prior
to deployment. They have also been split into separate files for easier customization. See the [Alerting Samples README](samples/alerts/README.md) for more details.


## Version 1.2.41 (19AUG2025)
* **Metrics**
  * [UPGRADE] Kube-Prometheus Stack Helm chart has been upgraded from 70.8.0 to 75.15.0.
  * [UPGRADE] Grafana Helm Chart (for OpenShift deployments) has been upgraded fom 8.13.1 to 9.3.0.
  * [UPGRADE] Prometheus Pushgateway Helm chart has been upgraded from 3.1.0 to 3.4.0.
  * [UPGRADE] The config-reloader has been upgraded from 0.81.0 to 0.83.0.
  * [UPGRADE] Grafana has been upgraded from 11.6.1 to 12.1.0.
  * [UPGRADE] The k8s-sidecar has been upgraded from 1.30.0 to 1.30.3.
  * [UPGRADE] Kube-State-Metrics has been upgraded from 2.15.0 to 2.16.0.
  * [UPGRADE] Prometheus has been upgraded from 3.2.1 to 3.5.0.
  * [UPGRADE] Prometheus Operator has been upgraded from 0.81.0 to 0.83.0.
  * [UPGRADE] OpenSearch Data Source Plugin to Grafana upgraded from 2.26.1 to 2.28.0


## Version 1.2.40 (15JULY2025)
* **Overall**
  * [REMOVAL] Removed the previously deprecated TLS sample.  Deploying with TLS enabled has been the default since version
1.2.15 (18JUL23).


## Version 1.2.39 (20JUN2025)
* **Metrics**
  * [FIX] Resolved an issue where some Grafana dashboards failed to load due to hardcoded Prometheus datasource references. In the previous release, the Prometheus datasource UID was standardized to `prometheus` to support the Grafana alerting system and provisioned alerts. However, some dashboards still contained hardcoded UIDs pointing to the old datasource configuration. This fix updates those references to use the correct UID, ensuring all dashboards now load and function as expected.


## Version 1.2.38 (17JUN2025)
* **Logging**
  * [ANNOUNCEMENT] The [OpenDistro for Elasticsearch (ODFE) project](https://opendistro.github.io/for-elasticsearch/) reached end-of-line in May of 2022 and our project moved to
  OpenSearch shorly thereafter.  This release removes all remaining support for ODFE; including support for migration from ODFE
  and ability to use utility scripts (e.g. change_internal_password.sh) with ealier ODFE-backed deployments.
  * [REMOVAL] Remove support for migrating from an earlier deployment which included ODFE.
  * [REMOVAL] Remove support for the `LOG_SEARCH_BACKEND` environment variable.  Scripts will terminate with an ERROR message if
  this environment variable is detected.
  * [CHANGE] The Fluent Bit Deployment used for Kubernetes Event collection can now be integrated into the
SAS Viya Workload node placement strategy.
  * [CHANGE] An obsolete configuration file related to the Event Router has been removed from the repo.
  * [UPGRADE] OpenSearch and OpenSearch Dashboards upgraded from 2.19.1 to 2.19.2.
  * [UPGRADE] OpenSearch Helm chart upgraded from 2.32.0 to 2.34.0.
  * [UPGRADE] OpenSearch Dashboards Helm chart upgraded from 2.28.0 to 2.30.0
  * [UPGRADE] Fluent Bit upgraded from 3.2.10 to 4.0.2
  * [UPGRADE] Fluent Bit Helm chart upgraded from 0.48.6 to 0.49.0
  * [UPGRADE] Elasticsearch Exporer upgraded from 1.8.0 to 1.9.0
  * [UPGRADE] Elasticsearch Exporer Helm chart upgraded from 6.6.1 to 6.7.2
  * [UPGRADE] OpenSearch Data Source Plugin to Grafana upgraded from 2.24.0 to 2.26.1

* **Metrics**
  * [FEATURE] A set of SAS Viya specific alerts is now deployed with Grafana.  Administrators can configure notifiers (which trigger messages via e-mail, Slack, SMS, etc. based on these alerts) and additional alerts via the Grafana web application after deployment.  Or, alternatively, notifiers and/or additional alerts can be defined prior to running the monitoring deployment script ( `deploy_monitoring_cluster.sh` ) by placing yaml files in `$USER_DIR/monitoring/alerting/` Note: Due to Grafana's use of a single folder namespace, the folders used to organize these new Alerts will also appear when viewing Dashboards and will appear to be empty.  When working with Dashboards, these folders can be ignored.


## Version 1.2.37 (13MAY2025)
* **Metrics**
  * [UPGRADE] Kube-Prometheus Stack Helm chart has been upgraded from 68.3.0 to 70.8.0.
  * [UPGRADE] Grafana Helm Chart (for OpenShift deployments) has been upgraded from 8.8.4 to 8.13.1.
  * [UPGRADE] Prometheus Pushgateway Helm chart has been upgraded from 2.17.0 to 3.1.0.
  * [UPGRADE] The config-reloader has been upgraded from 0.79.2 to 0.81.0.
  * [UPGRADE] Grafana has been upgraded from 11.4.0 to 11.6.1.
  * [UPGRADE] The k8s-sidecar has been upgraded from 1.28.0 to 1.30.0.
  * [UPGRADE] Kube-State-Metrics has been upgraded from 2.14.0 to 2.15.0.
  * [UPGRADE] Node-Exporter has been upgraded from 1.8.2 to 1.9.1.
  * [UPGRADE] Prometheus has been upgraded from 3.1.0 to 3.2.1.
  * [UPGRADE] Prometheus Operator has been upgraded from 0.79.2 to 0.81.0.
  * [UPGRADE] Prometheus Pushgateway has been upgraded from 1.11.0 to 1.11.1.
  * [UPGRADE] OpenSearch Data Source Plugin to Grafana upgraded from 2.23.1 to 2.24.0
  * [UPGRADE] Admission Webhook upgraded from v1.5.1 to v1.5.2
  * [CHANGE] Enable Grafana feature flag: prometheusSpecialCharsInLabelValues to improve handling of special characters in metric labels (addresses #699)

* **Logging**
  * [FIX] Resolved issue causing deploy_esexporter.sh to fail when doing an upgrade-in-place and serviceMonitor CRD is not installed.


## Version 1.2.36 (15APR2025)
* **Overall**
  * [ANNOUNCEMENT] As announced previously, this project now *requires*  the `yq` command-line processor for YAML.  Specifically, a recent version (4.32+) of the [Golang-based (Mike Farah) version of `yq`](https://github.com/mikefarah/yq)
needs to be installed.  While this utility is *currently* only used in a few places, we expect its use to become
much more extensive over time.
  * [FEATURE] The auto-generation of Ingress resources for the web applications has moved from *experimental*
to *production* status.  As noted earlier, this feature requires the `yq` utility.  See the
[Configure Ingress Access to Web Applications](https://documentation.sas.com/?cdcId=obsrvcdc&cdcVersion=v_003&docsetId=obsrvdply&docsetTarget=n0auhd4hutsf7xn169hfvriysz4e.htm#n0jiph3lcb5rmsn1g71be3cesmo8)
topic within the Help Center documentation for further information.
  * [FEATURE] The auto-generation of storageClass references for PVC definitions has moved from *experimental*
to *production* status.  As noted earlier, this feature requires the `yq` utility.  See the
[Customize StorageClass](https://documentation.sas.com/?cdcId=obsrvcdc&cdcVersion=v_003&docsetId=obsrvdply&docsetTarget=n0auhd4hutsf7xn169hfvriysz4e.htm#p1lvxtk81r8jgun1d789fqaz3lq1)
topic within the Help Center documentation for further information.
  * [FIX] Resolved an issue with the V4M Container which prevented the `oc` command from being installed properly.
  * [TASK] The V4M Dockerfile has been revised and simplified to speed up the build process and require less memory.
* **Metrics**
  * [FIX] Corrected bugs related to authentication/TLS configuration of Grafana sidecars on OpenShift which prevented auto-provisioning of
datasources and dashboards
* **Logging**
  * [UPGRADE] Fluent Bit upgraded from 3.2.6 to 3.2.10 (includes security fixes)
  * [UPGRADE] Fluent Bit Helm chart upgraded from 0.48.6 to 0.48.9


## Version 1.2.35 (18MAR2025)
* **Overall**
  * [ANNOUNCEMENT] Starting with our next release, this project will *require* that the `yq` command-line processor for YAML
be installed.  Specifically, a recent version (4.32+) of the [Golang-based (Mike Farah) version of `yq`](https://github.com/mikefarah/yq)
needs to be installed.
  * [EXPERIMENTAL] The auto-generation of Ingress resources for the web applications is now available on an *experimental*
basis.  Users are **only** required to provide a BASE_DOMAIN (e.g. cluster.example.com).  Host-based ingress is configured
by default although path-based ingress can be requested.  This *experimental* feature requires `yq` (Mike Farah) version
4.32.2+ be installed.  See [Autogenerated Ingress Definitions and Storage Class References](autogenerate.md) for more information.
* **Metrics**
  * [FIX] Corrected bug preventing the `create_logging_datasource.sh` script from being run on OpenShift clusters.
  * [CHANGE] As part of making the above fix, obsolete functionality related to running the `create_logging_datasource.sh`
script to deploy datasource within namespace/tenant-level instances of Grafana was removed.
  * [FIX] Corrected timing of call to `create_logging_datasource.sh` script within `deploy_monitoring_openshift.sh` script.
  * [CHANGE] The v4m-grafana service monitor was previously patched when TLS was enabled to defind the tlsConfig section. This is now
defined in `values-prom-operator-tls.yaml` to be consistent with the other services and is no longer patched.
* **Logging**
  * [FIX] Corrected a bug preventing requested container image details, inc. registry info, from being honored
  * [CHANGE]  The pod labels assigned to the OpenSearch Dashboards pod changed as part of the upgrade (see below).
  * [UPGRADE] OpenSearch and OpenSearch Dashboards upgraded from 2.17.1 to 2.19.1.
  * [UPGRADE] OpenSearch Helm chart upgraded from 2.26.0 to 2.32.0.
  * [UPGRADE] OpenSearch Dashboards Helm chart upgraded from 2.24.0 to 2.28.0
  * [UPGRADE] Fluent Bit upgraded from 3.1.9 to 3.2.6
  * [UPGRADE] Fluent Bit Helm chart upgraded from 0.47.10 to 0.48.6
  * [UPGRADE] Elasticsearch Exporer Helm chart upgraded from 6.5.0 to 6.6.1
  * [UPGRADE] OpenSearch Data Source Plugin to Grafana upgraded from 2.21.1 to 2.23.1


## Version 1.2.34 (18FEB2025)
* **Metrics**
  * [CHANGE] Removed temporary fix (added w/1.2.27) replacing a small number of Grafana dashboards
inherited from the Kube-Prometheus Stack Helm chart that did not work with Grafana 11.x due to Angular
migration or other issues. Current version of these dashboards all appear to be compatible with Grafana 11.x.
  * [CHANGE] Node Exporter deployment onto Mac and AIX nodes disabled by default.  This also suppresses
deployment of the (generally unused) `Node Exporter/MacOS` dashboard within Grafana.
  * [UPGRADE] Kube-Prometheus Stack Helm chart has been upgraded from 62.7.0 to 68.3.0.
  * [UPGRADE] Grafana Helm Chart (for OpenShift deployments) has been upgraded from 8.5.1 to 8.8.4.
  * [UPGRADE] Prometheus Pushgateway Helm chart has been upgraded from 2.14.0 to 2.17.0.
  * [UPGRADE] Alertmanager has been upgraded from 0.27.0 to 0.28.0.
  * [UPGRADE] The config-reloader has been upgraded from 0.76.1 to 0.79.2.
  * [UPGRADE] Grafana has been upgraded from 11.2.0 to 11.4.0.
  * [UPGRADE] The k8s-sidecar has been upgraded from 1.27.4 to 1.28.0.
  * [UPGRADE] Kube-State-Metrics has been upgraded from 2.13.0 to 2.14.0.
  * [UPGRADE] Prometheus has been upgraded from 2.54.1 to 3.1.0.
  * [UPGRADE] Prometheus Operator has been upgraded from 0.76.1 to 0.79.2.
  * [UPGRADE] Prometheus Pushgateway has been upgraded from 1.9.0 to 1.11.0.

* **Overall**
  * [CHANGE] A minor tweak to an internal function, `v4m_replace`, was made to improve its handling of
some special characters.
  * [CHANGE] A minor tweak to an internal function, `populateValuesYAML`, was made to sort the list of
files in the USER_DIR directory captured as part of deploying the V4M Helm Chart.
  * [FIX] Use locally-scoped IFS variable within the `display_notices` function

* **Tracing**
  * [UPGRADE] Upgraded Tempo from 2.2.0 to 2.7.0


## Version 1.2.33 (14JAN2025)
* **Logging**
  * [SECURITY] Fluent Bit log collecting pods no longer run as `root` user.  In addition, the database used to
maintain state information for the log collector has moved to a hostPath volume and been renamed. A new initContainer
has been added to handle migrating any existing state information and make adjustments to file ownership/permissions.
NOTE: This initContainer runs under as `root` user but only runs briefly during the initial deployment process.
  * [SECURITY] OpenSearch pods has been reconfigured to allow `readOnlyRootFilesystem` to be set to 'true'. A
new initContainer has been added to facilitate this.
  * [SECURITY] Runtime security controls for log monitoring stack (i.e. Fluent Bit, OpenSearch, OpenSearch
Dashboards and Elasticsearch Exporter) pods have been tightened.  Changes include: adding seccompProfile;
and disallowing privileged containers, privilege escalation and removing all Linux capabilities.  As noted
above, some initContainers require less restrictive security but these only run briefly during the initial
deployment process.
  * [SECURITY] On OpenShift, all Fluent Bit pods now use custom SCC objects to support changes described above.
  * [CHANGE] Improved handling of long log messages and those from some Crunchy Data pods

* **Metrics**
  * [FIX] Rule defintion for `:sas_launcher_pod_info:` updated to: support multiple SAS Viya deployments
running in same cluster and address a data problem seen on OpenShift when there is a significant delay (> 1s)
between when a pod being created and it being assigned an IP address.


## Version 1.2.32 (09DEC2024)
* **Overall**
  * [CHANGE] Comments added to user.env files within samples/generic-base to clarify security best-practices; other
cleanup.
* **Logging**
  * [SECURITY] Set `seccompProfile` to `RuntimeDefault` for OpenSearch, OpenSearch Dashboards and Fluent Bit pods in
non-OpenShift environments.


## Version 1.2.31 (15NOV2024)
* **Logging**
  * [UPGRADE] OpenSearch and OpenSearch Dashboards upgraded from 2.15.0 to 2.17.1
  * [UPGRADE] Elasticsearch Exporter upgraded from 1.7.0 to 1.8.0. Note that this included a change to the pod labels that
required a new serviceMonitor (elasticsearch-v2) be deployed.
  * [UPGRADE] Fluent Bit upgraded from 3.1.3 to 3.1.9
  * [UPGRADE] OpenSearch Data Source Plugin to Grafana upgraded from 2.18.0 to 2.21.1


## Version 1.2.30 (11OCT2024)
* **Logging**
  * [SECURITY] OpenSearch Dashboards pod `securityContext` updated to set allowPrivilegeEscalation to 'false'

* **Metrics**
  * [SECURITY] Metrics (collected by Kube State Metrics) related to Kubernetes Secret have been disabled
to eliminate the need to grant `list` permission (for Secret resources) to the KSM ClusterRole (see PR#684)
  * [CHANGE] The `create_logging_datasource.sh` script now uses the OpenSearch datasource plugin
rather the Elasticsearch datasource plugin when creating the **ViyaLogs** datasource in Grafana.
The plugin is downloaded and installed if it is not already in place.
  * [UPGRADE] Kube-Prometheus Stack Helm chart has been upgraded from 61.1.1 to 62.7.0.
  * [UPGRADE] Grafana Helm Chart (for OpenShift deployments) has been upgraded from 8.2.1 to 8.5.1.
  * [UPGRADE] Prometheus Pushgateway Helm chart has been upgraded from 2.13.0 to 2.14.0.
  * [UPGRADE] The config-reloader has been upgraded from 0.75.0 to 0.76.1.
  * [UPGRADE] Grafana has been upgraded from 11.1.0 to 11.2.0.
  * [UPGRADE] The k8s-sidecar has been upgraded from 1.26.1 to 1.27.4.
  * [UPGRADE] Kube-State-Metrics has been upgraded from 2.12.0 to 2.13.0.
  * [UPGRADE] Node-Exporter has been upgraded from 1.8.1 to 1.8.2.
  * [UPGRADE] Prometheus has been upgraded from 2.53.0 to 2.54.1.
  * [UPGRADE] Prometheus Operator has been upgraded from 0.75.0 to 0.76.1.
  * [UPGRADE] Prometheus Pushgateway has been upgraded from 1.8.0 to 1.9.0.


## Version 1.2.29 (16SEP2024)
* **Overall**
  * [DOCUMENTATION] Reorganization of content to improve readability and flow.
  * [TASK] Updated links (within markdown files, dashboards, etc.) to reflect documentation reorganization

* **Logging**
  * [CHANGE] Updated link to SAS documentation in the SAS Update Checker Report (within
OpenSearch Dashboards) to be version-independent

* **Metrics**
  * [FIX] Changed metric label (from 'CAS Version' to 'OS Version') on SAS CAS Overview
dashboard (within Grafana) to reflect information displayed
  * [FIX] Replace deprecated `oc serviceacounts get-token` command in deploy_monitoring_openshift.sh for OpenShift 4.16+


## Version 1.2.28 (13AUG2024)
* **Logging**
  * [UPGRADE] OpenSearch and OpenSearch Dashboards upgraded from 2.12.0 to 2.15.0
  * [UPGRADE] Fluent Bit upgraded from 3.0.6 to 3.1.3


## Version 1.2.27 (16JUL2024)
* **Overall**
  * [FIX] Modified renew-tls-certs.sh script to regenerate the root CA cert when renewing auto-generated certs

* **Metrics**
  * [CHANGE] Grafana dashboards for RabbitMQ upgraded to newer versions
  * [CHANGE] All Grafana dashboards (maintained as part of this project) migrated to Grafana 11
  * [CHANGE] Some Grafana dashboards inherited from the Kube-Prometheus Stack Helm chart do not
work with Grafana 11.x due to Angular migration or other issues. As a **temporary** fix, we have
removed these dashboards and replaced them with our versions of them.  **This fix will be removed when these issues have been resolved.**
  * [CHANGE] Sample of user-values-openshift-grafana.yaml added to generic-base sample
  * [CHANGE] Grafana is now deployed with the testFramework parameter set to false
  * [UPGRADE] Kube-Prometheus Stack Helm chart has been upgraded from 56.6.2 to 61.1.1.
  * [UPGRADE] Grafana Helm Chart (for OpenShift deployments) has been upgraded from 7.3.0 to 8.2.1.
  * [UPGRADE] Prometheus Pushgateway Helm chart has been upgraded from 2.6.0 to 2.13.0.
  * [UPGRADE] Alertmanager has been upgraded from 0.26.0 to 0.27.0.
  * [UPGRADE] The config-reloader has been upgraded from 0.71.2 to 0.75.0.
  * [UPGRADE] Grafana has been upgraded from 10.3.3 to 11.1.0.
  * [UPGRADE] The k8s-sidecar has been upgraded from 1.25.4 to 1.26.1.
  * [UPGRADE] Kube-State-Metrics has been upgraded from 2.10.1 to 2.12.0.
  * [UPGRADE] Node-Exporter has been upgraded from 1.7.0 to 1.8.1.
  * [UPGRADE] Prometheus has been upgraded from 2.49.1 to 2.53.0.
  * [UPGRADE] Prometheus Operator has been upgraded from 0.71.2 to 0.75.0.
  * [UPGRADE] Prometheus Pushgateway has been upgraded from 1.7.0 to 1.8.0.


## Version 1.2.26 (18JUN2024)
* **Overall**
  * [CHANGE] Eliminated use of `--short` option (deprecated in Kubernetes 1.28) from `kubectl version` commands

* **Logging**
  * [SECURITY] Upgraded to Fluent Bit 3.0.6 to address critical security vulnerability [(CVE-2024-4323)](https://fluentbit.io/blog/2024/05/21/statement-on-cve-2024-4323-and-its-fix/)

## Version 1.2.25 (14MAY2024)
* **Metrics**
  * [CHANGE] New Grafana dashboard Perf/Analysis added
  * [CHANGE] Server-Side Apply now used in monitoring/bin/deploy_dashboards.sh script

* **Tracing**
  * [UPGRADE] Upgraded Tempo from 2.2.0 to 2.4.1
  * [CHANGE] Performance enhancements made to Tempo configuration to handle more traces

## Version 1.2.24 (16APR2024)
* **Metrics**
  * [FIX] Connect to Grafana using https from auto-provisioning sidecar containers when TLS is enabled

* **Logging**
  * [FIX] Corrected parser definition for Consul messages to eliminate ERROR/WARNING messages in Fluent Bit pod logs
  * [CHANGE] Added parser/processing for Redis log messsages
  * [CHANGE] Added parser/processing for Calico (CNI) log messsages
  * [UPGRADE] Upgraded OpenSearch/OpenSearch Dashboards from 2.10.0 to 2.12.0
  * [UPGRADE] Elasticsearch Exporter has been upgraded from 1.6.0 to 1.7.0

## Version 1.2.23 (19MAR2024)
* **Overall**
  * [CHANGE] Drop support for OpenShift 4.11; the minimum supported version of OpenShift is now 4.12.
  * [FIX] Revised `samples/azure-deployment/README.md` to remove obsolete information and bring content up-to-date. (Fixes #612)

* **Metrics**
  * [ANNOUNCEMENT] In an upcoming release, we will be making a **BREAKING CHANGE** related to how the connection between Prometheus and
Alertmanager is configured.  Currently, we define the `prometheusSpec.alertingEndpoints.*` keys programmatically; but, after this change,
we will expect users to provide this information when they define the ingress resources associated with the metric monitoring applications
(e.g. Grafana, Prometheus and Alertmanger).  This will consolidate the connection and ingress configuration in the same place, the
`$USER_DIR/monitoring/user-values-prom-operator.yaml` file.  This change will only be a **BREAKING CHANGE** when updating an existing deployment
that uses ingress to reach the metric monitoring applications or when using an ingress configurations based on the previous ingress sample.
The [ingress sample](samples/ingress) has been updated to work with the new approach (see note below).  If you do not update your configuration before the
change is released, Prometheus will not be able to send alerts to Alertmanger after the change.  The release of this change is tenatively
scheduled for our 1.2.24 release (expected mid-April).
  * [FIX] Set environment variable `MON_TLS_PATH_INGRESS` to ensure correct datasource connection between Grafana
and Promethues in [Azure Deployment sample](samples/azure-deployment). (Fixes #614)
  * [CHANGE] Replaced the ghostunnel sidecar proxy with Grafana's native TLS capabilities and eliminated ghostunnel from the project.
  * [UPGRADE] Kube-prometheus-stack Helm chart has been upgraded from version 54.0.1 to	56.6.2
  * [UPGRADE] Prometheus Operator has been upgraded from version 0.69.1 to 0.71.2
  * [UPGRADE] Prometheus has been upgraded from version 2.47.1 to 2.49.1
  * [UPGRADE] Grafana has been upgraded from version 10.2.1 to 10.3.3
  * [UPGRADE] Grafana Helm Chart has been upgraded from version 7.0.4 to 7.3.0
  * [UPGRADE] K8s-sidecar	has been upgraded from version 1.25.2 to 1.25.4
  * [UPGRADE] Kube-state-metrics has been upgraded from version 2.10.0 to 2.10.1
  * [UPGRADE] Pushgateway has been upgraded from version 1.6.2 to 1.7.0
  * [UPGRADE] Pushgateway Helm Chart has been upgraded from version 2.4.2 to 2.6.0

* **Logging**
  * [FIX] Corrected comments referencing OpenSearch connection information in `samples/generic-base/logging/user-values-es-exporter.yaml`
and `logging/user-values-es-exporter.yaml`.
  * [FIX] Corrected typo in `logging/bin/deploy_fluentbit_azmonitor.sh` that prevented the script from executing properly.
  * [UPGRADE] Fluent Bit has been upgraded from version 2.1.10 to 2.2.2


## Version 1.2.22 (13FEB2024)
* **Overall**
  * [TASK] Refactored how container image and Helm chart version information is handled to permit automatically generating this information from files.  Note
that this change does NOT alter how users provide this information should they wish to change it.  User should continue to include this information in the
appropriate user values yaml file within their USER_DIR directory.  However, specifying a Helm chart or container image version different than the default
should rarely be necessary or appropriate.

* **Metrics**
  * [ANNOUNCEMENT] In an upcoming release, we will be making a **BREAKING CHANGE** related to how the connection between Prometheus and
Alertmanager is configured.  Currently, we define the `prometheusSpec.alertingEndpoints.*` keys programmatically; but, after this change,
we will expect users to provide this information when they define the ingress resources associated with the metric monitoring applications
(e.g. Grafana, Prometheus and Alertmanger).  This will consolidate the connection and ingress configuration in the same place, the
`$USER_DIR/monitoring/user-values-prom-operator.yaml` file.  This change will only be a **BREAKING CHANGE** when updating an existing deployment
that uses ingress to reach the metric monitoring applications or when using an ingress configurations based on the previous ingress sample.
The [ingress sample](samples/ingress) has been updated to work with the new approach (see note below).  If you do not update your configuration before the
change is released, Prometheus will not be able to send alerts to Alertmanger after the change.  The release of this change is tenatively
scheduled for our 1.2.23 release (expected mid-March).
  * [CHANGE] The [ingress samples](samples/ingress) have been updated to accomodate an upcoming, potentially breaking, change (see note above).  These updated
ingress samples can be used now, prior to the change being released, since they are compatible with both the existing and new behavior.
  * [FIX] Replaced obsolete container image name for OpenShift oauth proxy container

* **Logging**
  * [REMOVAL] The deploy_eventrouter.sh script has been removed.  The [Event Router component](https://github.com/vmware-archive/eventrouter) it deployed
is no longer actively developed and was replaced with a Fluent Bit deployment focused on collecting Kubernetes events in our 1.2.19 release.

* **Tracing**
  * [FEATURE] By default, the Tempo datasource will now add the logs datasource connection so traces and logs can be connected.

## Version 1.2.21 (17JAN2024)

* **Metrics**
  * [CHANGE] The KubeHpaMaxedOut alert has (effectively) been renamed KubeHpaMaxedOutMultiPod
  * [REMOVAL] Removed the Elasticsearch serviceMonitor from SAS Viya metric monitoring deployment.

* **Logging**
  * [FEATURE] The getlogs.py utility for exporting logs via the command line has been moved to "production"
from "experimental" status.  Documentation for this optional Python-based tool is available in the
[SAS Viya Monitoring for Kubernetes Help Center](https://documentation.sas.com/?softwareId=obsrv&softwareVersion=prod&docsetId=obsrvdply&docsetTarget=n0bzfdp3bn6p4vn1lj9pm2hy8t0q.htm).

## Version 1.2.20 (12DEC2023)

* **Metrics**
  * [CHANGE] Disabled init-chown-data initContainer that started with Grafana.
  * [FEATURE] Added a Grafana dashboard that monitors SAS Arke events.
  * [UPGRADE] Kube-prometheus-stack has been upgraded from version 48.3.2 to 54.0.1
  * [UPGRADE] Prometheus has been upgraded from version 2.46.0 to 2.47.1
  * [UPGRADE] Prometheus Operator has been upgraded from version v0.67.1 to v0.69.1
  * [UPGRADE] Grafana has been upgraded from version 10.0.3 to 10.2.1
  * [UPGRADE] Kube State Metrics has been upgraded from version 2.9.2 to 2.10.0
  * [UPGRADE] K8s-sidecar used with Grafana has been upgraded from version 1.25.0 to 1.25.2
  * [UPGRADE] Node Exporter has been upgraded from version 1.6.1 to 1.7.0
  * [UPGRADE] Prometheus Pushgateway has been upgraded from version 2.4.1 to 2.4.2

* **Logging**
  * [UPGRADE] Upgraded OpenSearch/OpenSearch Dashboards from 2.8.0 to 2.10.0
  * [UPGRADE] Upgraded Fluent Bit (for log collection) from 2.1.4 to 2.1.10
  * [UPGRADE] Upgraded Elaticsearch Exporter from 1.5.0 to 1.6.0
  * [REMOVAL] Removed the deprecated, experimental, script getlogs.sh from repo.  The Python-based getlogs.py script should be used instead.
  * [FIX] Corrected bug in change_internal_password.sh that prevented it from working

* **Tracing**
  * [FEATURE] Added node graph feature to Tempo data source in Grafana for more visualization options

## Version 1.2.19 (14NOV2023)

* **Overall**
  * [DOCUMENTATION] Documentation on TLS revised and expanded to include information on renewing TLS certificates
  * [CHANGE] OpenShift versions prior to 4.11 not supported

* **Metrics**
  * [FEATURE] Updated SAS Launched Jobs dashboards to include jobs with customized job name prefixes
  * [CHANGE] Grafana dashboard 'Logging - Fluent Bit' renamed to 'Fluent Bit - Log Collection'
  * [FIX] Corrected typo preventing deploy_monitoring_openshift.sh from running successfully when TRACING_ENABLE='true'
  * [FIX] ServiceMonitor definition for OpenSearch (w/in SAS Viya deployment) updated to align with new Kubernetes labels.

* **Logging**
  * [DEPRECATION] The script getlogs.sh is moved from 'experiemental' to 'deprecated' status and will be removed in an upcoming release.
The getlogs.py script should be used instead.
  * [CHANGE] Replaced Event Router component with a Fluent Bit deployment for collecting Kubernetes events.  Note that this
results in some changes: the properties.verb field is no longer available and only new events are captured.  The latter
change reduces the number of events collected and eliminates clutter.

## Version 1.2.18 (17OCT2023)

* **Metrics**
  * [FIX] Disable HTTP2 for sas-arke Service Monitor to allow metrics to be collected (Thank you @tynsh for PR #548)
  * [FIX] Updated Go podMonitors to eliminate scans of unnecessary ports or pods
  * [UPGRADE] Upgraded the Pushgateway Helm chart from 1.11.0 to 2.4.1.

* **Logging**
  * [CHANGE] The [Azure](samples/azure-deployment/logging) samples have been revised to reflect new default behavior of enabling TLS for intra-cluster communications.

## Version 1.2.17 (19SEP2023)

* **Overall**
  * [FEATURE] Deploying into an air-gapped environment using local Helm archive (.tgz) files is now supported.  In this scenario,
container images are still expected to be pulled from private container registry.  See
[Configure SAS Viya Monitoring for Kubernetes for an Air-Gapped Environment](https://documentation.sas.com/?cdcId=obsrvcdc&cdcVersion=default&docsetId=obsrvdply&docsetTarget=n0grd8g2pkfglin12bzm3g1oik2p.htm).
  * [FIX] Ensure forced updates of Helm repos actually occur
* **Metrics**
  * [REMOVAL] Remove previously deprecated (experimental) tenant-level metric monitoring components
  * [UPGRADE] - Kube-prometheus-stack has been upgraded from version 45.28.0 to 48.3.2
  * [UPGRADE] - Prometheus has been upgraded from version 2.44.0 to 2.46.0
  * [UPGRADE] - Prometheus Operator has been upgraded from version 0.65.1 to 0.67.1
  * [UPGRADE] - Grafana has been upgraded from version 9.5.5 to 10.0.3
  * [UPGRADE] - Kube State Metrics has been upgraded from version 2.8.2 to 2.9.2
  * [UPGRADE] - K8s-sidecar used with Grafana has been upgraded from version 1.24.0 to 1.25.0
  * [UPGRADE] - Node Exporter has been upgraded from version 1.5.0 to 1.6.1
  * [UPGRADE] - Prometheus Pushgateway has been upgraded from version 1.5.1 to 1.6.0

* **Logging**

* **Tracing**

## Version 1.2.16 (15AUG2023)
* **Overall**
  * [FEATURE] Deploying into an air-gapped environment from a private container registry is now supported.  See
[Configure SAS Viya Monitoring for Kubernetes for an Air-Gapped Environment](https://documentation.sas.com/?cdcId=obsrvcdc&cdcVersion=default&docsetId=obsrvdply&docsetTarget=n0grd8g2pkfglin12bzm3g1oik2p.htm).
  * [CHANGE] The IMAGE_INVENTORY.md file has been superseded by a new file, [ARTIFACT_INVENTORY.md](ARTIFACT_INVENTORY.md),
with more complete information about the project's deployment artifacts.
* **Metrics**
  * [CHANGE] - Moved to monitoring the OpenSearch instance w/in SAS Viya deployments with OpenSearch plugin;
added new corresponding OpenSearch Grafana dashboard.
  * [UPGRADE] Grafana has been upgraded from version 9.5.2 to 9.5.5. This version contains a fix to address vulnerability [CVE-2023-3128](https://nvd.nist.gov/vuln/detail/CVE-2023-3128)
  * [FIX] Removed hard-coded reference to 'monitoring' namespace in Prometheus URL w/in Grafana datasource
  * [FIX] Unset MON_TLS_PATH_INGRESS in samples/generic-base/monitoring/user.env
  * [DEPRECATION] Support for tenant-level metric monitoring (specifically, deploying tenant-level instances
of Prometheus and Grafana), is moved from 'experiemental' to 'deprecated' status and will be removed in
an upcoming release.

* **Logging**
  * [SECURITY] Deploy OpenSearch Dashboards pod with readOnlyRootFilesystem enabled

* **Tracing**
  * [FEATURE] Introduced new **experimental** ability to deploy tracing pipeline which includes Tempo and configuring Fluent Bit to ingest traces and output them to Tempo. As it is experimental, there is work left to be done, including documentation to accompany this feature.

## Version 1.2.15 (18JUL2023)
* **Overall**
  * [SECURITY] TLS for intra-cluster communications is now enabled by default.
  * [SECURITY] Use of HTTPS when accessing web applications now required by default.
  * [CHANGE] The [Ingress ](samples/ingress) and [TLS ](samples/tls) samples have been revised
to reflect new default behavior of enabling TLS for intra-cluster communications.

* **Logging**
  * [UPGRADE] OpenSearch and OpenSearch Dashboards upgraded from version 2.6.0 to 2.8.0
  * [CHANGE]  OpenSearch 2.8.0 introduces enhanced password complexity requirements for user
accounts.  Deployment and user creation scripts have been revised to generate a random password
if a requested password fails to meet the new password complexity requirement and emit a WARNING
message to the console output if this occurs.
  * [UPGRADE] Fluent Bit upgraded from version 2.0.9 to 2.1.4
  * [CHANGE]  Removed support for deprecated environment variable LOG_KB_TLS_ENABLE

## Version 1.2.14 (13JUN2023)

* **Overall**
  * [CHANGE] Kubernetes versions prior to 1.21 produce WARNING message; OpenShift versions prior to 4.10 not supported

* **Metrics**
  * [UPGRADE] - Kube-prometheus-stack has been upgraded from version 43.3.1 to 45.28.0
  * [UPGRADE] - Prometheus has been upgraded from version 2.40.7 to 2.44.0
  * [UPGRADE] - Prometheus Operator has been upgraded from version 0.62.0 to 0.65.1
  * [UPGRADE] - Grafana has been upgraded from version 9.3.1 to 9.5.2
  * [UPGRADE] - Kube State Metrics has been upgraded from version 2.7.0 to 2.8.2
  * [UPGRADE] - Pushgateway Helm chart has been upgraded from version 2.0.3 to 2.1.6
  * [UPGRADE] - K8s-sidecar used with Grafana has been upgraded from 1.22.0 to 1.24.0
  * [UPGRADE] - Ghostunnel has been upgraded from version 1.7.0 to 1.7.1

## Version 1.2.13 (16MAY2023)

* **Overall**
  * [CHANGE] The use of the ["SAS Viya"](https://github.com/sassoftware/viya4-monitoring-kubernetes#sas-viya-monitoring-for-kubernetes) name has been updated to reflect product name changes.
  * [CHANGE] Actual passwords are replaced with asterisks in deployed instances of the v4m Helm chart (e.g. v4m-logs, v4m-metrics, etc.).

* **Metrics**
  * [FIX] Fixed an issue that caused the Prometheus data source to fail in path-based Ingress deployments if Prometheus was not externalized
  * [FEATURE] Added "Go Routines" graph to the SAS Go Service Details dashboard in Grafana

## Version 1.2.12 (18APR2023)
* **Overall**
  * [FEATURE] Information about resource requests and limits added to documentation under [Minimum Resource Requirements](https://documentation.sas.com/?cdcId=obsrvcdc&cdcVersion=default&docsetId=obsrvdply&docsetTarget=n039q38k9nedd2n16rbbafwsw0ae.htm).
  * [CHANGE] Revised Kubernetes and OpenShift version-checking logic (inc. changing ERROR message to a WARNING)
  * [CHANGE] Updated Azure deployment sample to replace storage provisioner deprecated in AKS for K8s v1.26+
  * [FIX] Added logic to determine if service account exists before attempting to patch it

* **Metrics**
  * [FIX] Updated invalid defintion for Prometheus and Alertmanager service monitor that prevented the service monitor metrics to be collected.
  * [FIX] Added annotation to Alertmanager ingress resource to enable HTTPS access via nginx
  * [FIX] Added check in `deploy_monitoring_viya.sh` to ensure user workload monitoring is enabled for openshift clusters

* **Logging**
  * [UPGRADE] OpenSearch and OpenSearch Dashboards upgraded from version 2.4.1. to 2.6.0
  * [UPGRADE] Fluent Bit upgraded from version 2.0.8 to 2.0.9
  * [CHANGE]  Extended validation loop when deploying content into OpenSearch Dashboards and added message to user
  * [FIX] Added additional permissions to OpenSearch 'metricgetter' role to permit more metrics to be collected from OpenSearch
  * [CHANGE] The ingress samples, both with host-based and path-based ingress, were modified to work with
    OpenSearch Dashboards 2.4.1.

## Version 1.2.11 (14MAR2023)
* **Overall**
  * [FIX] Updated deployment logic to address an issue that was discovered when deploying with external tools such as Ansible.

* **Metrics**
  * [UPGRADE] - Kube-prometheus-stack has been upgraded from version 41.7.3 to 43.3.1
  * [UPGRADE] - Prometheus has been upgraded from version 2.39.0 to 2.40.7
  * [UPGRADE] - Prometheus Operator has been upgraded from version 0.60.0 to 0.62.0
  * [UPGRADE] - Grafana has been upgraded from version 9.2.3 to 9.3.1
  * [UPGRADE] - Alertmanager has been upgraded from version 0.24.0 to 0.25.0
  * [UPGRADE] - Node Exporter has been upgraded from version 1.3.1 to 1.5.0
  * [UPGRADE] - Kube State Metrics has been upgraded from version 2.5.0 to 2.6.0
  * [UPGRADE] - Pushgateway has been upgraded from version 1.4.3 to 1.5.1
  * [UPGRADE] - K8s-sidecar used with Grafana has been upgraded from 1.19.5 to 1.22.0
  * [CHANGE]  - Replaced ghostunnel for Prometheus and Alertmanager when `TLS_ENABLE=true` with their respective native TLS capability.

* **Logging**
  * [FIX] Adjust priority of ISM Policy for OpenShift infrastructure indices to ensure proper policy assignment
  * [FIX] Corrected messages in logging/bin/change_internal_password.sh showing commands to restart Fluent Bit and Elastic Exporter pods.


## Version 1.2.10 (14FEB2023)
* **Overall**
  * [SECURITY] Disabled the automounting of API credentials for all serviceAccount resources associated with deployed
    components. Automounting of credentials is now enabled at the _pod_ level in a small number of cases (Event Router,
    Fluent Bit, Kube State Metrics and Prometheus Operator) where needed to support required functionality.  If necessary,
    these changes can be disabled by setting the SEC_DISABLE_SA_TOKEN_AUTOMOUNT environment variable to 'false'.

* **Logging**
  * [UPGRADE] Moved to OpenSearch and OpenSearch Dashboards version 2.4.1.  As part of this change,
    an initContainer (fsgoup-volume - used to run a chown command) and the Performance Analyzer agent
    (which ran alongside OpenSearch) were disabled.  Both can be re-enabled, if necessary, by setting
    keys in your $USER_DIR/ user-values-opensearch.yaml file.
  * [CHANGE] The TLS samples, both with host-based and path-based ingress, were modified to work with
    OpenSearch Dashboards 2.4.1.
  * [FIX] On OpenShift, the deployment order of OpenSearch and OpenSearch Dashboards was reversed to resolve a timing
    issue related to the shared serviceAccount.
  * [UPGRADE] Introduced new **experimental** getlogs script written in python, to retrieve OpenSearch logs with filters and save to a file. Relevant documentation can be found [here](./logging/Export_Logs.md#export-logs-python-script---experimental)
  * [UPGRADE] Fluent Bit has been upgraded from version 1.9.9 to 2.0.8

* **Metrics**
  * [FIX] Updated recording rule logic to restore functionality to the SAS Launched Jobs dashboards.

## Version 1.2.9 (17JAN2023)
* **Overall**
  * [FEATURE] Added a new script, renewal-tls-certs.sh, which handles renewing TLS certificates autogenerated during the deployment process, and, restarts application pods to pick up renewed certificates.  The script can also be used to restart application pods for organization using their own custom certs.

* **Metrics**
  * [FEATURE] Added link to the SAS Viya Monitoring for Kubernetes Help Center page on the Welcome screen in Grafana
  * [FEATURE] Add new 'SAS Micro Analytic Serivce' dashboard to Grafana
  * [FIX] Eliminated 'Templating'/'Datasource not found' error in Grafana PostgreSQL Database dashboard

* **Logging**
  * [FIX]  - Improved handling of log messages from RabbitMQ and Consul

## Version 1.2.8 (13DEC2022)

* **Overall**
  * [ANNOUNCEMENT] - The documentation for this project has been redesigned and is now located in the [SAS Viya Monitoring for Kubernetes Help Center](https://documentation.sas.com/?cdcId=obsrvcdc&cdcVersion=default&docsetId=obsrvwlcm&docsetTarget=titlepage.htm). 
    A limited amount of documentation, primarily related to experimental features, remains available as markdown files in the project repo.

* **Metrics**
  * [FIX] - Restored various container-related metrics that were being filtered out after an update.
  * [FIX] - Restore metrics after move to Crunchy Data v.5
  * [FIX] - Data source created by the create_logging_datasource script no longer shows a depreciation notice.

* **Logging**
  * [FIX]  - Limited Access User Can NOT Generate CSV via OpenSearch Dashboards Reporting

## Version 1.2.7 (02DEC2022)

* **Logging**
  * [FIX] - Pin to specific Helm chart version (4.15.1) in logging/bin/deploy_esexporter.sh
  * [UPGRADE] - Fluent Bit has been upgraded from version 1.9.6 to 1.9.9

## Version 1.2.6 (15NOV2022)

* **Metrics**
  * [FIX] - Remove v4m-kubelet service when removing cluster-level metric monitoring components
  * [FIX] - Added patch for API Token that caused the deploy_monitoring_openshift script to fail during deployment.

* **Logging**
  * [FIX] Updated Fluent Bit processing to handle log messages from Crunchy Data version 5
  * [FIX] Updated Fluent Bit configuration to use `Allowlist_key` instead of `Whitelist_key` modifier as it has been deprecated and is ignored.

## Version 1.2.5 (04NOV22)

* **Metrics**
  * [SECURITY] Upgraded metrics monitoring components to address CVE-2022-37434
  * [DEPRECATION] For security reasons, access to Prometheus and AlertManager via NodePort is no longer enabled by default. Set the environment variable PROM_NODEPORT_ENABLE=true to replicate previous behavior.
  * [UPGRADE] - Kube-prometheus-stack has been upgraded from version 36.6.1 to 41.7.3
  * [UPGRADE] - Prometheus has been upgraded from version 2.36.2 to 2.39.0
  * [UPGRADE] - Prometheus Operator has been upgraded from version 0.57.0 to 0.60.0
  * [UPGRADE] - Grafana has been upgraded from version 9.0.3 to 9.2.3
  * [UPGRADE] - Kube State Metrics has been upgraded from version 2.5.0 to 2.6.0
  * [UPGRADE] - K8s-sidecar used with Grafana has been upgraded from 1.19.2 to 1.19.5
  * [UPGRADE] - TLS Proxy sidecar (ghostunnel) for monitoring components has been upgraded from 1.6.1 to 1.7.0

## Version 1.2.4 (18OCT22)

* **Overall**
  * [CHANGE] Support for Kubernetes 1.21 has been dropped.
  * [FIX] Updated the Dockerfile so that the subdirectories are preserved in the Docker container.

* **Metrics**
  * [FIX] Added Service Monitor definition to permit metric collection from OpenSearch instance within individual SAS Viya deployments.
  * [FIX] Customizations in the user-values-prom-operator.yaml file under the alertmanagerSpec will now be applied correctly.

* **Logging**
  * [UPGRADE] Opensearch and Opensearch Dashboards has been upgraded from 1.32 to 1.35
  * [UPGRADE] Elasticsearch Exporter has been upgraded from 1.2.1 to 1.5.0

## Version 1.2.3 (20SEP22)

* **Overall**
  * [FEATURE] - The V4M container now includes OpenSSL so that you can run the deployment with TLS.
  * [FEATURE] - [IMAGE_INVENTORY.md](https://github.com/sassoftware/viya4-monitoring-kubernetes/blob/master/IMAGE_INVENTORY.md) file now includes init containers that are used in the project.
  * [FIX] - A temporary file created when using OpenSSL for TLS certificate generation is no longer left behind after certs are generated

* **Metrics**
  * [UPGRADE] - Kube-prometheus-stack has been upgraded from version 32.0.0 to 36.6.1
  * [UPGRADE] - Prometheus has been upgraded from version 2.33.1 to 2.36.2
  * [UPGRADE] - Prometheus Operator has been upgraded from version 0.54.0 to 0.57.0
  * [UPGRADE] - Grafana has been upgraded from version 8.4.1 to 9.0.3
  * [UPGRADE] - AlertManager has been upgraded from version 0.23.0 to 0.24.0
  * [UPGRADE] - Kube State Metrics has been upgraded from version 2.3.0 to 2.5.0
  * [UPGRADE] - PushGateway has been upgraded from version 1.4.2 to 1.4.3

* **Logging**
  * [UPGRADE] - Fluent Bit has been upgraded from version 1.8.7 to 1.9.6
  * [FIX] - Removed unnecessary retrieval of the OpenSearch 'admin' credentials from logging/bin/deploy_osd.sh

## Version 1.2.2 (16AUG22)

* **Overall**
  * [CHANGE] - The 'master' branch of the project repository was renamed to "main".

* **Metrics**
  * [CHANGE] - Added 'sas-viya' and 'sas-workload-orchestrator' tags to the two SAS Launched Jobs dashboards in Grafana.
  * [CHANGE] - Support for tenant-level metric monitoring (specifically, deploying tenant-level instances of Prometheus and Grafana) has been moved to "experimental" status. This reflects concerns about its architecture, scalability and supportability.

* **Logging**
  * [CHANGE] - The documentation about log monitoring has been extensively revised and relocated to the [SAS Viya Administration Help Center](http://documentation.sas.com/doc/en/sasadmincdc/default/callogging/titlepage.htm). The affected markdown-based documentation files stored in this repository have been updated to point to the new documentation location.
  * [FIX] - OpenSearch tenant-level indexes with apparently missing tenant information (i.e. index names fitting the pattern "viya_logs-myviya-____-2022-07-23") were being created rather than storing some log messages in namespace-level indexes.
  * [FIX] - A change in the container name used by SAS CAS Server resulted in some log messages not being stored in the right OpenSearch index.

## Version 1.2.1 (19JUL22)

* **Monitoring**
  * [FEATURE] - change_grafana_admin_password script has been created to change the Grafana admin password.
  * [FIX] - Fixed issue where the logging data source would not be successfully created if you changed the Grafana admin password using the kubectl exec command provided at the end of the monitoring deployment tasks.
  * [FIX] - Fixed a bug where the Viya monitoring deployment script would not remove older, v4m-viya Helm chart.

* **Logging**
  * [CHANGE] - The es_nodeport_enable.sh and es_nodeport_disable.sh scripts used to enable and disable access to OpenSearch via NodePort, respectively, have been replaced with bin/configure_nodeport.sh which includes additional functionality.  See [Configure Access Via NodePorts](http://documentation.sas.com/doc/en/sasadmincdc/default/callogging/n0l4k3bz39cw2dn131zcbat7m4r1.htm).
  * [CHANGE] - Completed various clean-up tasks and tweaks related to the move to OpenSearch.  The order in which the log monitoring components are deployed has been modified to reduce start-up time and increase reliability.  Logic related to creating access controls has been moved to deploy_opensearch_content.sh (rather than deploy_osd_content.sh).  Message text has been revised to eliminate references to Elasticsearch and Kibana, replacing them (as appropriate) with references to OpenSearch and OpenSearch Dashboards (respectively).

## Version 1.2.0 (14JUN22)

* **Overall**
  * [CHANGE] - Support for Kubernetes 1.20 and OpenStack 4.7 has been dropped.

* **Monitoring**
  * [CHANGE] - create_elasticsearch_datasource script has been changed to create_logging_datasource and supports both Opensearch and Elasticsearch data source creation.
  * [FIX] - Fixed issue where namespace dropdown on "PostgreSQL" and "PostgreSQL Database" dashboards would not correctly filter information on the dashboards.

* **Logging**
  * [CHANGE] - OpenSearch 1.3.2 replaces Open Distro for Elasticsearch as the search technology used for log monitoring.  This change includes replacing Elasticsearch with OpenSearch and Kibana with OpenSearch Dashboards.  This involves changes in the names and format of the yaml files used with Helm.  See [Differences between Open Distro for Elasticsearch and OpenSearch](https://github.com/sassoftware/viya4-monitoring-kubernetes/blob/master/logging/Differences_between_ODFE_and_OpenSearch.md) for details.  Documentation has been updated to reflect the move to OpenSearch.
  * [CHANGE] - Script and files names related to the deployment of log monitoring components were simplified and standardized.

## Version 1.1.8 (17MAY22)

* **Overall**
  * [FIX] - Fixed some Kubernetes-related messages were being displayed without log levels.
  * [CHANGE] - Running scripts on OpenShift 4.9 no longer generates a WARNING message.

* **Monitoring**
  * [FIX] - Updated SAS Viya logo on the Grafana Welcome screen so that it is easier to see on darker background.
  * [FIX] - Fixed an issue that pod names were concatenated when multiple instances of tenant monitoring have been deployed.
  * [CHANGE] - Combined the functionality of the create_elasticsearch_datasource_cluster.sh and create_elasticsearch_datasource_tenant.sh scripts into one script (create_elasticsearch_datasource.sh).

* **Logging**
  * [ANNOUNCEMENT] - In our next release, we expect to move to using OpenSearch rather than Open Distro for Elasticseach as the search back-end supporting our log monitoring capabilities. While this change will have only minor impact on the user interface (primarily some cosmetic changes), it will have a more significant impact on the deployment process. Therefore, this should be considered a breaking change. It will involve:
    * changes to many script names, including the names of the primary deployment and removal scripts;
    * changes to the names and structure of the user value (yaml) files used with the Helm charts;
    * changes to the topology and configuration of search pod; and,
    * changes in product/application terminology (OpenSearch replacing Elasticsearch; OpenSearch Dashboards replacing Kibana).
  * Organizations wanting to get more familiar with the new technology stack are encouraged to deploy it on an experimental basis on a test cluster separate from their current "production" cluster.  This can be done by running the deploy_logging_opensearch.sh script in the logging/bin sub-directory.  Customizations to the OpenSearch and OpenSearch Dashboards configuration can be provided via the user-values-elasticsearch-opensearch.yaml and user-values-osd-opensearch.yaml files, respectively, in the logging sub-directory of the directory identified via the USER_DIR environment variable.  We have OpenSearch-specific files in the Azure Deployment, Ingress and TLS samples to handle two of the most common customization scenarios.  Please note that file names may change as this moves from experimental to production status.
  * The deployment process handles migrating the current set of collected log messages in the many scenarios. However, migration is not supported in some scenarios, such as the configuration documented in the min-logging sample (i.e. sample/min-logging) in the project repository.
  * [CHANGE] - Improved handling of log messages emitted by SingleStore.

## Version 1.1.7 (19APR22)

* **Overall**
  * [FEATURE] - Added a document to the project repository, [IMAGE_INVENTORY.md](https://github.com/sassoftware/viya4-monitoring-kubernetes/blob/master/IMAGE_INVENTORY.md),
    listing all container images used by pods when deploying this
    project using default values and deploying all components.
  * [FIX] - Modified naming of Helm releases of the internal V4M chart used
    to capture deployment information to support deploying log and metric
    monitoring components in the same namespace.
  * [EXPERIMENTAL] - A [Docker file](https://github.com/sassoftware/viya4-monitoring-kubernetes/blob/master/v4m-container/Dockerfile)
    to allow you to work with this project in a containerized environment.
    This eliminates virtually all pre-requisites and concerns about properly
    configuring your environment. See the associated [README.md](https://github.com/sassoftware/viya4-monitoring-kubernetes/tree/master/v4m-container#readme)
    for more information.

* **Monitoring**
  * [EXPERIMENTAL] - A new script, `create_elasticsearch_datasource.sh`, that
    creates datasource(s) which allow collected log messages collected to be
    viewed within Grafana.

* **Logging**
  * [FEATURE] - New role-based access controls and roles are created during
    initial deployment and the onboarding process to facilitate the creation
    of datasource(s) which allow collected log messages collected to be
    viewed in Grafana.
  * [FIX] - Corrected annotations on Grafana ingress objects in the Azure
    Deployment sample. (Fixes #318)
  * [EXPERIMENTAL] - Running `logging/bin/deploy_logging_opensearch.sh` instead
    of `logging/bin/deploy_logging_open.sh` will deploy log monitoring with
    OpenSearch 1.3.1 (instead of Open Distro for Elasticsearch 1.13.3) as the
    search back-end.  [OpenSearch](http://opensearch.org) will become the default (only) back-end
    in a coming release.  The files `user-values-elasticsearch-opensearch.yaml`
    and `user-values-osd-opensearch.yaml` replace the `user-values-elasticsearch.yaml`
    file for providing user-supplied values during the Helm deployment process
    and use a different set of keys.

## Version 1.1.6 (15MAR22)

* **Monitoring**
  * [CHANGE] Monitoring component versions were updated
    * kube-prometheus-stack 19.0.3 -> 32.0.0
    * Prometheus Operator 0.51.2 -> 0.54.0
    * Prometheus 2.30.3 -> 2.33.1
    * Grafana 8.2.1 -> 8.4.1
    * node-exporter 1.2.2 -> 1.3.1
    * kube-state-metrics 2.2.1 -> 2.3.0
  * [CHANGE] The PostgreSQL Database and two RabbitMQ dashboards were refreshed from upstream
  * [FIX] The Grafana data source was not configured properly when TLS was enabled and using path-based ingress
  * [DOC] Comments were added to help users specify retention time and size for Prometheus

* **Logging**
  * [FIX] Removed hard-coded references to a specific namespace
  * [FIX] Eliminated a spurious ERROR message generated by trap function
  * [CHANGE] Removed references to deprecated NODE_NAME environment variable from scripts
  * [CHANGE] Replaced hard-coded 90 second wait for Elasticsearch PVC binding with a loop that checks its status
    to allow for quicker execution.

## Version 1.1.5 (15FEB22)

* **Monitoring**
  * [CHANGE] - The SAS Viya Welcome dashboard has been updated with a
    cleaner design and an improved layout
  * [EXPERIMENTAL] - Setting `ELASTICSEARCH_DATASOURCE=true` when running
    `monitoring/bin/deploy_monitoring_cluster.sh`  will configure an
    Elasicsearch data source for Grafana that enables viewing and querying of
    logs from Grafana dashboards. Logging must already be deployed for this
    to function properly.
  * [EXPERIMENTAL] - Enhanced dashboards for SAS Go services, SAS Java
    services, and CAS support viewing logs in Grafana. Setting
    `ELASTICSEARCH_DATASOURCE=true` or `VIYA_LOGS_DASH=true` will deploy
    the updated dashboards to replace the prior versions.

* **Logging**
  * [FEATURE] - Enhanced multi-line support is now enabled by default in
    Fluent Bit
  * [FEATURE] - `logging/bin/change_internal_password.sh` now supports the
    recently added `logadm` user

  * [CHANGE] - The deprecated `KB_TLS_ENABLE` flag has been removed. Kibana TLS
    is now controlled via the normal `TLS_ENABLE` and `LOG_TLS_ENABLE` flags
  * [FIX] - Several status check  in scripts have been simplified to use
    `kubectl wait`
  * [FIX] - All logging components now specify Kubernetes resource requests
  * [FIX] - Event router is now properly deployed to the `logging` namespace
    when setting `NODE_PLACEMENT_ENABLE=true` or `LOG_NODE_PLACEMENT_ENABLE=true`
  * [DOC] - The [documentation on how to adjust log retention](logging/Log_Retention.md)
    has been revised to improve clarity and correct errors.  Fixes #261.

## Version 1.1.4 (31JAN22)

* **Logging**

  * [SECURITY] Move to use Open Distro for Elasticsearch 1.13.3 (addresses LOG4J
    security vulnerability)

## Version 1.1.3 (14JAN22)

### **UPDATE: Due to incomplete remediation of the log4j issue, do not use 1.1.3; use a more recent version

* **Overall**
  * [CHANGE] The [ingress sample](samples/ingress) is deprecated in favor of
    the [TLS sample](samples/tls)
  * [FIX] The [TLS Sample](samples/tls) is now more consistent across
    monitoring/logging and host/path-based ingress
  * [FIX] The [CloudWatch sample](samples/cloudwatch) has been updated to support
    IMDSv2, which is used by [viya4-iac-aws](https://github.com/sassoftware/viya4-iac-aws)
  * [CHANGE] Samples have been reviewed and updated as needed for
    consistency and correctness

* **Monitoring**

  * No changes this release

* **Logging**
  * [FEATURE] A new Kibana user `logadm` has been created.  This user is intended
    to be the _primary_ Kibana used for routine day-to-day log monitoring.  See
    [The logadm User and Its Access Controls](logging/Limiting_Access_to_Logs.md#the-logadm-user-and-its-access-controls).
  * [CHANGE] Documentation on security and controling access to log messages
    has been revised extensively.  See [Limiting Access to Logs](logging/Limiting_Access_to_Logs.md)
  * [CHANGE] The Event Router component is now deployed to the logging ($LOG_NS) namespace
    instead of to the `kube-system` namespace. During upgrades of existing deployments,
    Event Router will be removed from the `kube-system` namespace and redeployed in the
    logging ($LOG_NS) namespace.
  * [FIX] Upgrade of an existing deployment using Open Distro for Elasticsearch 1.7.0 to the
    current release (which uses Open Distro for Elasticsearch 1.13.2) no longer fails.

## Version 1.1.2 (13DEC21)

### **UPDATE: Due to incomplete remediation of the log4j issue, do not use 1.1.2; use a more recent version

* **Overall**
  * [CHANGE] Samples now use Ingress v1 for Kubernetes 1.22 compatibility

* **Monitoring**
  * [CHANGE] Monitoring components now use Ingress v1 for Kubernetes 1.22 compatibility
  * [FIX] The SAS Jobs dashboards properly handle large numbers of jobs
  * [FIX] The network metric recording rule for SAS Jobs has been fixed to
    support kube-state-metrics 2.x
  * [FIX] Using LOG_COLOR_ENABLE=false now shows log levels in output
  * [FIX] Deployments without an active TERM now run properly again
  * [FIX] Perf/Utilization dashboard metrics display properly again

* **Logging**
  * [SECURITY] Moved to Open Distro for Elasticsearch 1.13.3 (addresses LOG4J
    security vulnerability)
  * [FEATURE] Access controls supporting a new class of users with access to
    all log messages are now created during the deployment process.
  * [FEATURE] Kibana content in a given directory is loaded as a single 'batch'
    rather than individually during the deployment process.
  * [TASK] Feature-flag logic controlling enablement of Kibana tenant spaces
    and other application multi-tenancy related capabilities has been removed
    since these capabilities are no longer optional.
  * [FIX] The path-based ingress sample for accessing Kibana after the move to
    Open Distro for Elasticsearch 1.13.2 now works.
  * [FIX] Improvements for handling failures when deploying specific components
    made in logging deployment scripts
  * [FIX] New Fluent Bit configuration setting to prevent "stale" Kubernetes
    metadata being added to collected log messages.

## Version 1.1.1 (18NOV21)

* **Overall**

  * [FIX] Running in a non-interactive shell (no `$TERM`) caused automated
    deployments to fail

* **Known Issues**
  * On Openshift clusters, upgrading an existing deployment using Open Distro
    for Elasticsearch 1.7.0 to this release (which uses Open Distro for
    Elasticsearch 1.13.2) fails. Deploying this release onto a new OpenShift
    cluster is possible.

## Version 1.1.0 (15NOV21)

* **Overall**

  * [FEATURE] A new flag LOG_VERBOSE_ENABLE is now available to suppress detailed
    logging during script execution. The default setting of this flag is true.

* **Monitoring**
  * [CHANGE] Most monitoring component versions have been updated
    * kube-prometheus-stack Helm chart upgraded from 15.0.0 to 19.0.3
    * Prometheus Operatator upgraded from 0.47.0 to 0.51.2
    * Prometheus upgraded from 2.26.1 to 2.30.3
    * Alertmanager upgraded from 0.21.0 to 0.23.0
    * Grafana upgraded from 7.5.4 to 8.2.1
    * Node Exporter upgraded from 1.0.1 to 1.2.2
    * kube-state-metrics upgraded from 1.9.8 to 2.2.1
  * [FIX] Several dashboards were fixed to adjust to the kube-state-metrics
    2.x metrics
  * [FIX] The KubeHpaMaxedOut alert has been patched to not fire when max
    instances == current instances == 1

* **Logging**
  * [CHANGE] Open Distro for Elasticsearch (i.e. Elasticsearch and Kibana)
    upgraded to version 1.13.2. This includes significant changes to Kibana
    user-interface, see [Important Information About Kibana in the New Release](logging/README.md#important-information-about-kibana-in-the-new-release)
    for details.

  * [FEATURE] A significant number of changes to support application
    multi-tenancy in SAS Viya; including the ability to limit users to log
    messages from a specific Viya deployment and tenant. See
    [Tenant Logging](logging/Tenant_Logging.md) for details.

* **Known Issues**
  * On Openshift clusters, upgrading an existing deployment using Open Distro
    for Elasticsearch 1.7.0 to this release (which uses Open Distro for
    Elasticsearch 1.13.2) fails. Deploying this release onto a new OpenShift
    cluster is possible.

## Version 1.0.13 (20OCT21)

* **Logging**
  * [FIX] Addressed a serious issue (introduced in Version 1.0.12) that
    prevented the successful deployment of the logging components when configured
    using ingress

## Version 1.0.12 (18OCT21)

### **UPDATE: Due to a serious bug, do not use 1.0.12; use a more recent version

* **Overall**
  * [CHANGE] The minimum supported version of OpenShift is now 4.7. OpenShift
    support itself is still experimental
  * [FIX] There is now a check for the presence of the `sha256sum` utility
    in the `PATH`
  * [FIX] There is now a timeout (default 10 min) when deleting namespaces
    using `LOG_DELETE_NAMESPACE_ON_REMOVE` or `MON_DELETE_NAMESPACE_ON_REMOVE`
    The timeout can be set via `KUBE_NAMESPACE_DELETE_TIMEOUT`

* **Monitoring**
  * [FIX] Metrics will be properly collected from the SAS Deployment Operator
  * [CHANGE] Internal improvements, refactoring and preparations for future support
    of application multi-tenancy in SAS Viya
  * [FIX] The two SAS Jobs dashboards have been updated and slightly optimized

* **Logging**
  * [CHANGE] Fluent Bit has been upgraded to version 1.8.7
  * [CHANGE] Internal improvements, refactoring and preparations for future support
    of application multi-tenancy in SAS Viya

## Version 1.0.11 (13SEP21)

* **Monitoring**
  * [FEATURE] SAS Job dashboards now support a 'queue' filter for SAS Workload
  Orchestrator
  * [FEATURE] SAS Job dashboards 'Job' filter now displays user-provided
  job names if available
  * [DEPRECATION] In the next release, NodePorts will be disabled by default
  for Prometheus and AlertManager for security reasons. Set the environment
  variable `PROM_NODEPORT_ENABLE=true` to maintain current behavior as it will
   default to 'false' in the next release

* **Logging**
  * Internal improvements, refactoring and preparations for application multi-
  tenancy in SAS Viya

## Version 1.0.10 (16AUG21)

* **Overall**
  * [FEATURE] The version of `viya4-monitoring-kubernetes` deployed is now
  saved in-cluster for support purposes

* **Monitoring**
  * [FIX] Grafana update fails with PVC multi-attach error

* **Logging**
  * [FEATURE] SAS Update Checker Report added to Kibana
  * [FIX] Enabled NodePort for Elasticsearch causes update-in-place to fail
  * [FIX] Eventrouter references deprecated version of K8s authorization API

## Version 1.0.9 (19JUL21)

* **Overall**
  * [FEATURE] OpenShift version checking has been added
    * Version 4.6.x is supported
    * Version 4.5 or lower generates an error
    * Version 4.7 or higher generates a warning
  * [FEATURE] Integration with the SAS Viya workload node placement strategy
    can be enabled with `NODE_PLACEMENT_ENABLE=true`
  * [FEATURE] OpenShift: Path-based ingress can be enabled
    with `OPENSHIFT_PATH_ROUTES=true`

* **Monitoring**
  * [FIX] OpenShift: Some of the Perf dashboards displayed empty charts
  * [CHANGE] Prometheus version changed from 2.26.0 to 2.26.1
  * [FEATURE] OpenShift: A custom route hostname can be set with
    `OPENSHIFT_ROUTE_HOST_GRAFANA`
  * [FIX] The memory limit of the Prometheus Operator has been increased
    to 1 GiB

* **Logging**
  * [CHANGE] Fluent Bit has been updated to version [1.7.9](https://fluentbit.io/announcements/v1.7.9/)
  * [FEATURE] Fluent Bit disk buffering is now enabled
  * [FIX] Fluent Bit pods were not restarted properly during an
    upgrade-in-place
  * [FIX] OpenShift: Upgrade-in-place now functions properly
  * [FEATURE] OpenShift: A custom route hostname can be set with
    `OPENSHIFT_ROUTE_HOST_KIBANA` and `OPENSHIFT_ROUTE_HOST_ELASTICSEARCH`

## Version 1.0.8 (14JUN21)

* **Monitoring**
  * [EXPERIMENTAL] OpenShift automation
    * Deployment to OpenShift clusters is now supported via
      `monitoring/bin/deploy_monitoring_openshift.sh`
    * OpenShift authentication for Grafana is enabled by default, but can be
      disabled using `OPENSHIFT_AUTH_ENABLE=false`
    * TLS is always enabled for both ingress and in-cluster communication
    * OpenShift support is still under development. Usage and features may
      change until the feature set is finalized.
    * Documentation is available in [Deploying Monitoring on OpenShift](monitoring/OpenShift.md)
  * [FEATURE] The new `NGINX_DASH` environemnt variable now controls whether
  the NGINX dashboard gets deployed when using `deploy_monitoring_*.sh` or
  `deploy_dashboards.sh`.

* **Logging**
  * [EXPERIMENTAL] OpenShift automation
    * Deployment to OpenShift clusters is now supported via
      `logging/bin/deploy_logging_open_openshift.sh`
    * OpenShift support is still under development. Usage and features may
      change until the feature set is finalized.
    * Documentation is available in [Deploying Log Monitoring on OpenShift](logging/OpenShift.md)
  * [FEATURE] Container runtimes other than Docker are now supported.
    The container runtime is now determined during script execution and
    will be used to determine the format of container logs.  However,
    the `KUBERNETES_RUNTIME_LOGFMT` environment varible can be used to
    explicitly identify the format of container logs (e.g. docker or cri-o).

## Version 1.0.7 (17MAY21)

* **Overall**
  * Research was completed that will enable OpenShift support in a future release

* **Monitoring**
  * [CHANGE] Severtal component versions have been updated
    * [Grafana](https://github.com/grafana/grafana/blob/main/CHANGELOG.md#754-2021-04-14):
    7.4.1 -> 7.5.4
    * [Prometheus](https://github.com/prometheus/prometheus/blob/main/CHANGELOG.md#2260--2021-03-31):
    2.24.1 -> 2.26.0
    * [Prometheus Operator](https://github.com/prometheus-operator/prometheus-operator/blob/master/CHANGELOG.md#0470--2021-04-13):
    0.45.0 -> 0.47.0
    * [Prometheus Operator Helm Chart](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack):
    13.7.2 -> 15.0.0
    * [kube-state-metrics](https://github.com/kubernetes/kube-state-metrics/blob/master/CHANGELOG.md):
    1.9.7 -> 1.9.8
  * [FIX] Upgrade-in-place of the Prometheus Pushgateway fails
  * [FIX] CAS dashboard: Uptime widget format changed
  * [FIX] CAS dashboard: Dashboard errors with some CAS configurations
  * [Instructions are now available](monitoring/Troubleshooting.md#issue-manually-deleting-the-monitoring-namespace-does-not-delete-all-components)
  for manual cleanup if the monitoring namespace is deleted instead of running
  the remove_* scripts

* **Logging**
  * [Instructions are now available](logging/Troubleshooting.md#issue-manually-deleting-the-logging-namespace-does-not-delete-all-components)
  for manual cleanup if the logging namespace is deleted instead of running
  the remove_* scripts
  * [FIX] The change_internal_password.sh script no longer fails if Helm is not
  installed (Helm was never required)

## Version 1.0.6 (19APR21)

* **Overall**
  * [FEATURE] Custom names for the NGINX controller service are now supported
  via the `NGINX_SVCNAME` environment variable (or `user.env` setting).
  * [CHANGE] Several updates to documentation have been made to improve clarity
  and organize the content in a more useful way.

* **Monitoring**
  * [FEATURE] There is a [new sample](samples/gke-monitoring) that demonstrates
  how to enable Google Cloud's Operation Suite to collect metrics a Prometheus
  instance that is scraping metrics from SAS Viya components
  * [CHANGE] The [Amazon CloudWatch sample](samples/cloudwatch) has been
  updated to include many more metrics and mappings. Almost all metrics exposed
  by SAS Viya and third party components are now mapped properly to sets of
  dimensions. A new [reference](samples/cloudwatch/reference.md) documents
  the metrics by dimention, by source, and by metric name.

* **Logging**
  * [FIX] Missing Kubernetes metadata on log messages from some pods (inc. CAS
  server pod) has been fixed.  Prior to fix, the kube.namespace field was set
  to `missing_ns` and all other `kube.*` fields were not present.

## Version 1.0.5 (15MAR21)

* **Overall**
  * There is a new document discussing support of various
  [Cloud providers](Cloud_Providers.md)

* **Monitoring**
  * [FEATURE] The `monitoring/bin/deploy_dashboards.sh` script now accepts a
  file or directory argument to deploy user-provided dashboards
  * [FEATURE] A new `$USER_DIR/monitoring/dashboards` directory is now
  supported to supply user-provided dashboards at deployment time
  * [FEATURE] The new [CloudWatch sample](samples/cloudwatch) provides
  instructions on configuring the CloudWatch agent to scrape metrics
  from SAS Viya components
  * [FEATURE] The browser-accessible URL for Grafana is now included in
  the output of `monitoring/bin/deploy_monitoring_cluster.sh` (including
  if ingress is configured)
  * [CHANGE] Several component versions have been upgraded
    * [Prometheus](https://github.com/prometheus/prometheus/blob/main/CHANGELOG.md#2240--2021-01-06):
    v2.23.0 -> v2.24.0
    * [Grafana](https://github.com/grafana/grafana/blob/master/CHANGELOG.md#741-2021-02-11):
    7.3.6 -> 7.4.1
    * [Prometheus Operator](https://github.com/prometheus-operator/prometheus-operator/blob/master/CHANGELOG.md#0450--2021-01-13):
    0.44.1 -> 0.45.0
    * [kube-prometheus-stack](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack):
    12.8.0 -> 13.7.2
  * [CHANGE] The following optional Grafana plugins are no longer installed by default:
    * grafana-piechart-panel
    * grafana-clock-panel
    * camptocamp-prometheus-alertmanager-datasource
    * flant-statusmap-panel
    * btplc-status-dot-panel
  * [CHANGE] [cert-manager](https://cert-manager.io/docs/usage/certificate/) resources
  now use 'v1' to align with their use in SAS Viya 4.x

* **Logging**
  * [FEATURE] The browser-accessible URL for Kibana included in the output
  of `logging/bin/deploy_logging_open.sh` now takes into account ingress
  configuration
  * [EXPERIMENTAL] A new _experimental_ script `logging/bin/getlogs.sh`
  allows exporting logs to CSV format [`Documentation`](logging/Export_Logs.md)
  * [FIX] The `logging/bin/change_internal_password.sh` script no longer
  outputs passwords as debug messages

## Version 1.0.4 (15FEB21)

* **Overall**
  * Improved documentation for overall deployment process
  * Improved documentation related to use of TLS
  * Removed references to TLS in ingress sample (samples/ingress); TLS enabled
  ingress shown in TLS sample (samples/tls)

* **Monitoring**
  * [FIX] ENABLE_TLS should set proper port and targetport for v4m-prometheus service
  * [FIX] Remove memory limit on kube-state-metrics
  * [FIX] Kubernetes Cluster Dashboard disk usage not working on EKS

* **Logging**
  * Moved Helm chart from deprecated `stable/fluent-bit` to `fluent/fluent-bit`
  * Fluent Bit version upgraded from 1.5.4 to 1.6.10

## Version 1.0.3 (15Jan21)

* **Overall**
  * Significantly improved documentation for deployment customization
  * `KEEP_TMP_DIR` option added to keep the temporary working directory
  around for troublshooting purposes
  * There is now an early check for `kubectl` cluster admin capabilities

* **Monitoring**
  * Component versions upgraded
    * Helm Chart: 11.1.3->12.8.0
    * Prometheus Operator: 0.43.2->0.44.1
    * Prometheus: v2.22.2-> v2.23.0
    * Grafana: 7.3.1->7.3.6
  * The application filter on the SAS Java Services dashboard is now sorted
  * The Perf/Node Utilization dashboard now uses node names instead of IP
  addresses to identify nodes

* **Logging**
  * Moved Helm chart from deprecated `stable/elasticsearch-exporter` to
  `prometheus-community/elasticsearch-exporter`
  * Improved handling of log message fragment created due to excessively long
  log messages (>16KB)
  * FIX: Eliminated hard-coded namespace in change_internal_password.sh script

## Version 1.0.2 (15Dec20)

* Fixed breaking script error in TLS
* Minor tweaks to SAS Java Services and Perf/Node Utilitzation dashboards

## Version 1.0.1 (14Dec20)

* **Overall**
  * **[BREAKING CHANGE]** - The default passwords for both Grafana and Kibana
  are now randomly generated by default. The generated password is logged
  during the initial deployment. It is possible to explicitly set each
  password via environment variables or `user.env` files.
  * TLS support has been enhanced with improved logging and more accurate
  checking of when `cert-manager` is required
  * Helm 2.x has reached end-of-life and support for it has been removed
* **Monitoring**
  * The `KubeHpaMaxedOut` alert has been modified to only trigger if the
  max replicas is > 1
* **Logging**
  * Refactored deployment/removal scripting internals
  * Added new dashboards & visualizations to Kibana
  * Added support for non-standard Docker root

## Version 1.0.0 (18Nov20)

This is the first public release.

* **Overall**
  * Minor edits and cleanup to README files and sample user response files

* **Monitoring**
  * Grafana version bumped to 7.3.1
  * Prometheus Operator version bumped to 0.43.2
  * Prometheus version bumped to 2.22.2
  * Prometheus Pushgateway version bumped to 1.3.0

## Version 0.1.3 (11NOV20)

* **Overall**
  * [Helm 2.x has reached end-of-life](https://github.com/helm/helm/releases/tag/v2.17.0)
  and is no longer supported. Helm 3.x is now required.
  * Support added for the [SAS Viya Workload Node Placement](https://go.documentation.sas.com/?cdcId=itopscdc&cdcVersion=default&docsetId=dplyml0phy0dkr&docsetTarget=p0om33z572ycnan1c1ecfwqntf24.htm&locale=en)
    * By default, monitoring and logging pods are deployed to untainted nodes
    * A new flag, `NODE_PLACEMENT_ENABLE` supports deploying pods to appropriate
    workload node placement nodes

* **Monitoring**
  * Several helm charts have moved from [stable](https://charts.helm.sh/stable)
  to [prometheus-community](https://github.com/prometheus-community/helm-charts).
  * The [prometheus-operator](https://github.com/helm/charts/tree/master/stable/prometheus-operator)
  helm chart has been deprecated and moved to
  [kube-prometheus-stack](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack).
  * SAS Java and Go ServiceMonitors converted to PodMonitors to properly
  support merged services

* **Logging**
  * Support for SAS Viya move to Crunchy Data 4.5
  * Support for [changing retention period](logging/Log_Retention.md) of log messages
  * Node anti-affinity for Elasticsearch replicas
  * Support for multi-role Elasticsearch nodes (including [sample](samples/esmulti/README.md)
  to demonstrate usage)
  * Additional documentation on using TLS
  * Removed traces of support for ODFE "demo" security configuration
  * [Alternate monitoring solution](logging/Azure_log_analytics_workspaces.md)(proof-of-concept):
  Fluent Bit
  ==> Azure Monitor (Log Analytics workspace)

## Version 0.1.2 (20OCT20)

* **Monitoring**
  * Support for sas-elasticsearch metric collection
  * Refreshed Istio dashboard collection
  * Samples refactored out of monitoring/logging directories into a top-level
  `samples` directory. Additionally, each subdirectory is structured to be
  compatible with [`USER_DIR`](README.md/#customization) customizations.
  * A new sample, [`generic-base`](samples/generic-base) has been created as
  a template for customization. It contains a full set of user response files
  available to customize.
  * Documentation for the samples has been improved
* **Logging**
  * Kubernetes events are now stored in the index associated with the namespace
  of the source of the event instead of a global (cluster) index
  * Multiple fixes to RBAC scripts

## Version 0.1.1 (22SEP20)

* Adjust to breaking Helm 3.3.2 change([Issue #1](https://github.com/sassoftware/viya4-monitoring-kubernetes/issues/1))
* Refactored samples into a top-level `samples` directory
* Force in-cluster TLS for logging ([Issue #2](https://github.com/sassoftware/viya4-monitoring-kubernetes/issues/2))

## Version 0.1.0 (16Sept20)

* Initial versioned release
