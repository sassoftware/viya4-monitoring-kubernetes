# Deployment on Azure

This sample shows customizations for deploying on Microsoft Azure. The sample
uses Contour as the ingress controller and auto-generates the HTTPProxy resources
for the web applications (`AUTOGENERATE_INGRESS=true`, `INGRESS_TYPE=contour`).
Contour must be installed in the cluster. For manual HTTPProxy configuration, see
the [Contour sample](../contour).

In addition, the sample auto-generates the configuration needed to identify a
specific StorageClass to use for the PVCs (`AUTOGENERATE_STORAGECLASS=true`).

_Note: this feature does **not** create any StorageClass resources, it only allows you
to identify an existing StorageClass. The StorageClass referenced must already exist._

## Instructions

1. Copy this directory to a local directory. For example:

```bash
cp samples/azure-deployment my-viya4mon-user-dir -r
```

2. Set `STORAGECLASS` in `user.env` to the StorageClass to use for all PVCs.
To use different StorageClasses per component, set `PROMETHEUS_STORAGECLASS`,
`ALERTMANAGER_STORAGECLASS`, `GRAFANA_STORAGECLASS`, `PUSHGATEWAY_STORAGECLASS`
or `OPENSEARCH_STORAGECLASS`. See [Customize StorageClass](https://documentation.sas.com/?cdcId=obsrvcdc&cdcVersion=default&docsetId=obsrvdply&docsetTarget=n0auhd4hutsf7xn169hfvriysz4e.htm#p1lvxtk81r8jgun1d789fqaz3lq1).

> [!IMPORTANT]
> The `azuredisk-v4m` StorageClass used in this sample is only an example created
> primarily for demonstration purposes. It is neither a recommendation nor a requirement.
> You can set `STORAGECLASS` to the name of any StorageClass. The only requirement is
> that the StorageClass must exist prior to running the deployment scripts.

3. Set `BASE_DOMAIN` in `user.env` to the host name used to access the web
applications. `ROUTING` selects path-based (default) or host-based routing (see
[Access the Applications](#access-the-applications)). To use TLS certificates for the
generated HTTPProxy resources, set `INGRESS_CERT` and `INGRESS_KEY`. If you do not
set them, create the `v4m-ingress-tls-secret` Secret in the `monitoring` and `logging`
namespaces. Otherwise the generated HTTPProxy resources remain invalid. See
[Configure Access to Web Applications](https://documentation.sas.com/?softwareId=obsrv&softwareVersion=prod&docsetId=obsrvdply&docsetTarget=n0auhd4hutsf7xn169hfvriysz4e.htm#n0jiph3lcb5rmsn1g71be3cesmo8).

4. Add additional customization as desired.

5. Run this command to set the `USER_DIR` environment variable to the local path 
   (change the command to use local path that you created in step 1):

```bash
export USER_DIR=my-viya4mon-user-dir
```

6. If you use the `azuredisk-v4m` StorageClass, run this command to create it:

```bash
kubectl apply -f $USER_DIR/azuredisk-v4m.yaml
```

Skip this step if you set `STORAGECLASS` to a different StorageClass. As noted in
step 2, `azuredisk-v4m` is only an example for demonstration purposes, and the
StorageClass you specify must exist prior to running the deployment scripts.

7. Run the standard deployment scripts to deploy monitoring and logging 
components in Azure.

## Access the Applications

With path-based routing (`ROUTING=path`), the web applications are available at
the following URLs, where `host.cluster.example.com` is the value of `BASE_DOMAIN`:

* `https://monitoring.host.cluster.example.com/grafana`
* `https://logging.host.cluster.example.com/dashboards`

With host-based routing (`ROUTING=host`), they are available at:

* `https://grafana.host.cluster.example.com`
* `https://dashboards.host.cluster.example.com`

The URLs are also shown at the end of the deployment.

This sample does not make Prometheus, Alertmanager and OpenSearch available since these
web applications do not provide any sort of user-authentication. However,
if you want to make these applications available, set `PROMETHEUS_INGRESS_ENABLE`,
`ALERTMANAGER_INGRESS_ENABLE` or `OPENSEARCH_INGRESS_ENABLE` to `true` in `user.env`.
