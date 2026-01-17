# OTel Node.js Auto-Instrumentation Demo

A sample Express.js application demonstrating **OpenTelemetry auto-instrumentation** using the OTel Operator on Kubernetes. No manual OTel SDK code is required in the application—traces are automatically collected via the Operator's init container injection.

## 📁 Project Structure

```
otel-app/
├── index.js              # Express application (no OTel code)
├── package.json          # Node.js dependencies
├── Dockerfile            # Container image definition
├── deployment.yaml       # Kubernetes Deployment with OTel annotations
└── instrumentation.yaml  # OTel Instrumentation CR (configures auto-instrumentation)
```

---

## 🚀 API Endpoints

### 1. Health Check

```http
GET /
```

**Description:** Simple health check endpoint.

**Response:**
```json
{
  "status": "ok",
  "timestamp": "2026-01-17T14:58:52.921Z"
}
```

**Example:**
```bash
curl http://localhost:3000/
```

---

### 2. Fibonacci Calculator

```http
GET /fibonacci/:n
```

**Description:** Calculates the n-th Fibonacci number using an iterative algorithm.

**Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `n` | integer | Position in Fibonacci sequence (0 to 40) |

**Response:**
```json
{
  "n": 10,
  "result": 55
}
```

**Error Response (n > 40 or invalid):**
```json
{
  "error": "n must be <= 40 to prevent timeout"
}
```

**Example:**
```bash
curl http://localhost:3000/fibonacci/10
```

---

### 3. Checkout Simulation

```http
POST /checkout
```

**Description:** Simulates a multi-step checkout process with:
1. **DB Query** (100ms delay)
2. **Payment Gateway** (300ms delay, 20% random failure rate)
3. **Inventory Update** (100ms delay)

**Response (Success):**
```json
{
  "status": "success",
  "orderId": 54321
}
```

**Response (Payment Failed - 20% chance):**
```json
{
  "error": "Payment Gateway Failed"
}
```

**Example:**
```bash
curl -X POST http://localhost:3000/checkout
```

---

### 4. Generate Traces (Manual Trigger)

```http
GET /generate-traces
```

**Description:** Manually triggers a trace generation cycle by calling all endpoints internally.

**Response:**
```json
{
  "status": "Traces generated"
}
```

**Example:**
```bash
curl http://localhost:3000/generate-traces
```

---

## 🔄 Automatic Trace Generation

The application **automatically generates traces** without manual intervention:

- **On Startup:** Generates traces 5 seconds after the server starts
- **Every 30 Seconds:** Calls all endpoints (health, fibonacci, checkout) to produce continuous trace data

This is useful for demo purposes to keep traces flowing into GCP Cloud Trace.

---

## 🛠️ How It Works

### Application Code (`index.js`)

The Express application is **intentionally simple** with no OpenTelemetry SDK code. It contains:

1. **Standard Express endpoints** (`/`, `/fibonacci/:n`, `/checkout`)
2. **Internal HTTP client** to call itself for trace generation
3. **setInterval** for automatic periodic trace generation

### Auto-Instrumentation Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                     Kubernetes Pod                              │
├─────────────────────────────────────────────────────────────────┤
│  1. Init Container (opentelemetry-auto-instrumentation-nodejs)  │
│     └── Copies OTel SDK to shared volume                        │
├─────────────────────────────────────────────────────────────────┤
│  2. Express Container                                           │
│     ├── NODE_OPTIONS=--require autoinstrumentation.js           │
│     ├── OTEL_EXPORTER_OTLP_ENDPOINT=http://collector:4318       │
│     └── OTEL_SERVICE_NAME=express-server                        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│              OpenTelemetry Collector                            │
│  ├── Receives traces via OTLP (HTTP port 4318)                  │
│  └── Exports to Google Cloud Trace                              │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    GCP Cloud Trace                              │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📦 Deployment

### Prerequisites

1. **OpenTelemetry Operator** installed in the cluster
2. **OpenTelemetry Collector** deployed (with `googlecloud` exporter)
3. **Instrumentation CR** applied in the target namespace

### Deploy the Application

```bash
# 1. Apply the Instrumentation CR
kubectl apply -f instrumentation.yaml

# 2. Deploy the application
kubectl apply -f deployment.yaml

# 3. Verify the pod has the init container
kubectl -n application describe pod -l app=application
```

### Build & Push Image

```bash
# Set your image name
export IMAGE_NAME=us-central1-docker.pkg.dev/<PROJECT>/otel-sample-repo/otel-sample-app
export IMAGE_TAG=latest

# Build for multi-arch and push
docker buildx build \
  --platform linux/amd64,linux/arm64 \
  --push \
  -t ${IMAGE_NAME}:${IMAGE_TAG} \
  .
```

---

## 🔧 Configuration

### `instrumentation.yaml`

Configures the OTel Operator's auto-instrumentation behavior:

| Field | Value | Description |
|-------|-------|-------------|
| `exporter.endpoint` | `http://otel-gcp-collector.otel-system.svc.cluster.local:4318` | Collector OTLP HTTP endpoint |
| `propagators` | `tracecontext, baggage` | W3C Trace Context propagation |
| `sampler.type` | `parentbased_traceidratio` | Sampling strategy |
| `sampler.argument` | `1` | Sample 100% of traces |

### `deployment.yaml` Annotations

| Annotation | Value | Description |
|------------|-------|-------------|
| `instrumentation.opentelemetry.io/inject-nodejs` | `true` | Enables Node.js auto-instrumentation |
| `instrumentation.opentelemetry.io/name` | `nodejs-instrumentation` | References the Instrumentation CR |

---

## 🧪 Testing

### Verify Auto-Instrumentation Injection

```bash
# Check that NODE_OPTIONS is set
kubectl -n application exec <POD_NAME> -- env | grep NODE_OPTIONS
# Should output: NODE_OPTIONS= --require /otel-auto-instrumentation-nodejs/autoinstrumentation.js
```

### Test Endpoints

```bash
# From inside the cluster
kubectl -n application exec <POD_NAME> -- curl -s http://localhost:3000/
kubectl -n application exec <POD_NAME> -- curl -s http://localhost:3000/fibonacci/15
kubectl -n application exec <POD_NAME> -- curl -s -X POST http://localhost:3000/checkout
```

### Check Collector Logs

```bash
kubectl -n otel-system logs -l app.kubernetes.io/name=otel-gcp-collector --tail=50
```

### View Traces in GCP

1. Go to **GCP Console** → **Trace**
2. Filter by service name: `express-server`
3. Traces should appear within 1-2 minutes

---

## 📝 Environment Variables (Injected by Operator)

| Variable | Example Value |
|----------|---------------|
| `OTEL_SERVICE_NAME` | `express-server` |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://otel-gcp-collector.otel-system.svc.cluster.local:4318` |
| `OTEL_PROPAGATORS` | `tracecontext,baggage` |
| `OTEL_TRACES_SAMPLER` | `parentbased_traceidratio` |
| `OTEL_TRACES_SAMPLER_ARG` | `1` |
| `NODE_OPTIONS` | `--require /otel-auto-instrumentation-nodejs/autoinstrumentation.js` |

---

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| No traces in GCP | Check collector logs for errors; verify Workload Identity is configured |
| Init container not present | Ensure `Instrumentation` CR exists in the same namespace |
| `NODE_OPTIONS` not set | Restart the deployment after applying Instrumentation CR |
| Port mismatch errors | Use port **4318** (HTTP) for Node.js, not 4317 (gRPC) |
