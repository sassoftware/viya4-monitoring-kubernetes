# Directing Components to Specific Nodes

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
components to nodes that you choose. The sample uses a dedicated node pool
that is identified by the value `v4m`, and it treats all of the SAS Viya node
pools (`cas`, `compute`, `connect`, `stateful`, and `stateless`) as unsuitable
for the components.

## Using This Sample

You can customize your deployment by specifying values in `user.env` and `*.yaml`
files. These files are stored in a local directory outside of your
repository that is identified by the `USER_DIR` environment variable.

Unlike most samples, the files in this sample are not intended to be copied
to your `USER_DIR` directory as they are. Each file contains only the
`tolerations` and `affinity` stanzas for a component. Copy the stanzas for
the components that you want to direct to specific nodes into the
corresponding files in your `USER_DIR` directory.

### Prepare the Nodes

Add a label and a taint to each node that you want the components to run on.
The label enables the components to find the nodes. The taint prevents other
pods from being scheduled on the nodes.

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

If you use a label, a taint, or a value other than the ones shown, change the
`tolerations` and `affinity` stanzas to match.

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

### Deploy

After you finish modifying the customization files, deploy the
metric-monitoring and log-monitoring components using the standard deployment
scripts.

## Notes

* Do not set `NODE_PLACEMENT_ENABLE`, `MON_NODE_PLACEMENT_ENABLE`, or
  `LOG_NODE_PLACEMENT_ENABLE` to `true` for the components that you configure
  with this sample.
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
