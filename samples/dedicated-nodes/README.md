# Running Components on Dedicated Nodes

**Note:** This sample is provided for users who want to control which
Kubernetes nodes (or node pools) the SAS Viya Monitoring for Kubernetes
components run on. It is not a recommended configuration, and it is not
required. If you do not have a specific need to control where the components
run, do not use this sample.

By default, the metric-monitoring and log-monitoring components can be
scheduled on any available node. If you set the `NODE_PLACEMENT_ENABLE`
environment variable to `true`, the components instead follow the SAS Viya
workload node placement strategy and are directed to the SAS Viya `stateless`
and `stateful` node pools.

This sample presents a third option: directing one, some, or all of the
components to nodes that you choose. It is separate from, and is not used
with, the SAS Viya workload node placement strategy. The sample also directs
the components away from the SAS Viya node pools (`cas`, `compute`, `connect`,
`stateful`, and `stateless`). This is a preference, not a requirement: if the
dedicated nodes cannot accept a pod, the pod can still run on a SAS Viya node
that does not have a taint. See [Notes](#notes).

The sample uses the value `v4m` to identify the dedicated nodes. This value is
only an example. It has no special meaning to SAS Viya Monitoring for
Kubernetes, and you can use any other value that you prefer. See
[Use a Different Value](#use-a-different-value).

## Using This Sample

You can customize your deployment by specifying values in `user.env` and `*.yaml`
files. These files are stored in a local directory outside of your
repository that is identified by the `USER_DIR` environment variable.

Unlike most samples, the files in this sample are not intended to be copied
to your `USER_DIR` directory as they are. Each `*.yaml` file contains only the
`tolerations` and `affinity` stanzas for one or more components. Copy the
stanzas for the components that you want to direct to specific nodes into the
corresponding files in your `USER_DIR` directory.

### Prepare the Nodes

Add a label and a taint to each node that you want the components to run on.
The label enables the components to find the nodes. The taint prevents other
pods from being scheduled on the nodes, with two exceptions:

* Pods that tolerate the taint can still run on the nodes. These include pods
  that tolerate all taints, such as Node Exporter, the Fluent Bit pods that
  collect log messages, and many Kubernetes system pods.
* Pods that are already running on the nodes when you add the taint are not
  removed.

These commands use the example value `v4m`:

```bash
kubectl label nodes <node-name> workload.sas.com/class=v4m
kubectl taint nodes <node-name> workload.sas.com/class=v4m:NoSchedule
```

If you use a managed Kubernetes service, specify the label and the taint
when you create the node pool so that they are applied to every node in the
pool, including nodes that are added later.

For more information, see
[Taints and Tolerations](https://kubernetes.io/docs/concepts/scheduling-eviction/taint-and-toleration/)
and
[Assigning Pods to Nodes](https://kubernetes.io/docs/concepts/scheduling-eviction/assign-pod-node/)
in the Kubernetes documentation.

### Use a Different Value

You can replace `v4m` with any valid Kubernetes label value, such as
`monitoring`. Use the same value in all of these places:

* the label and the taint on the nodes
* the `value` field in each `tolerations` stanza that you copy
* the `In` expression in each `affinity` stanza that you copy (`nodeAffinity`
  for OpenSearch)

Keep the quotation marks around the value in the `tolerations` and `affinity`
stanzas (for example, `"v4m"`). Without them, a numeric value such as `123` is
read as a number rather than a string, and Kubernetes rejects it.

Do not use a value that SAS Viya uses for its own node pools, such as
`stateless` or `stateful`.

### Configure the Components

You can configure one, some, or all of the components. For each component
that you want to direct to the nodes, copy the `tolerations` and `affinity`
stanzas from the sample file to the same file in your `USER_DIR` directory.

| Component | File |
|---|---|
| Prometheus Operator, Prometheus, Alertmanager, Grafana, kube-state-metrics | `monitoring/user-values-prom-operator.yaml` |
| Prometheus Pushgateway | `monitoring/user-values-pushgateway.yaml` |
| Grafana (OpenShift only) | `monitoring/user-values-openshift-grafana.yaml` |
| OpenSearch | `logging/user-values-opensearch.yaml` |
| OpenSearch Dashboards | `logging/user-values-osd.yaml` |
| Elasticsearch Exporter | `logging/user-values-es-exporter.yaml` |
| Fluent Bit (Kubernetes events collector) | `logging/user-values-fluent-bit-events.yaml` |

In `monitoring/user-values-prom-operator.yaml`, each component has its own
section (for example, `prometheus` or `grafana`). Copy only the sections for
the components that you want to configure. If your file already contains a
section with the same name, add the stanzas to the existing section rather
than adding the section a second time.

The OpenSearch Helm chart uses a `nodeAffinity` stanza rather than an
`affinity` stanza. Use the stanza as it appears in the sample file.

### Disable Workload Node Placement

The `user.env` file in this sample sets `NODE_PLACEMENT_ENABLE` to `false`,
which is the default value. If the `user.env` file in your `USER_DIR` directory
sets this variable to `true`, change it to `false`.

### Deploy

After you finish modifying the customization files, deploy the
metric-monitoring and log-monitoring components using the standard deployment
scripts.

## Notes

* Do not set `NODE_PLACEMENT_ENABLE`, `MON_NODE_PLACEMENT_ENABLE`, or
  `LOG_NODE_PLACEMENT_ENABLE` to `true` when you use this sample.
* The sample expresses the node pool as a preference
  (`preferredDuringSchedulingIgnoredDuringExecution`). If none of the labeled
  nodes can accept a pod, the pod can be scheduled on any other node that
  does not have a taint. To require the labeled nodes, move the
  `workload.sas.com/class` expression that specifies `v4m` to the
  `requiredDuringSchedulingIgnoredDuringExecution` stanza. If you do so, a
  pod remains in the `Pending` state when none of those nodes can accept it.
* The `kubernetes.azure.com/mode` expression keeps the components off the
  system node pool on Microsoft Azure Kubernetes Service (AKS). It has no
  effect on other platforms.
* Node Exporter and the Fluent Bit pods that collect log messages are not
  included in this sample. They must run on every node in the cluster in
  order to collect metrics and log messages from each node.
* If the components are already deployed, a pod that uses a persistent volume
  might be unable to move to a node in a different availability zone than
  its volume.
