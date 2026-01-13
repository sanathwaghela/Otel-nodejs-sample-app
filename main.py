import logging
import os
import time
import random

from fastapi import FastAPI, HTTPException, Request
from opentelemetry import trace
from opentelemetry._logs import set_logger_provider
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

# --- Configuration ---
OTLP_ENDPOINT = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
SERVICE_NAME = os.environ.get("OTEL_SERVICE_NAME", "python-otel-demo")

# --- OTel Setup ---
def configure_otel():
    """
    Configures OpenTelemetry Tracing and Logging providers.
    """
    resource = Resource.create({
        "service.name": SERVICE_NAME,
        "service.instance.id": str(random.randint(1000, 9999)),
    })

    # Tracing
    tracer_provider = TracerProvider(resource=resource)
    trace.set_tracer_provider(tracer_provider)
    trace_exporter = OTLPSpanExporter(endpoint=OTLP_ENDPOINT, insecure=True)
    span_processor = BatchSpanProcessor(trace_exporter)
    tracer_provider.add_span_processor(span_processor)

    # Logging
    logger_provider = LoggerProvider(resource=resource)
    set_logger_provider(logger_provider)
    log_exporter = OTLPLogExporter(endpoint=OTLP_ENDPOINT, insecure=True)
    log_processor = BatchLogRecordProcessor(log_exporter)
    logger_provider.add_log_record_processor(log_processor)

    # Attach to Python Logger
    handler = LoggingHandler(level=logging.NOTSET, logger_provider=logger_provider)
    logging.getLogger().addHandler(handler)
    logging.getLogger().setLevel(logging.INFO)

configure_otel()
tracer = trace.get_tracer(__name__)
logger = logging.getLogger(__name__)

# --- FastAPI App ---
app = FastAPI(title="OTel Demo App")
# Auto-instrument FastAPI
FastAPIInstrumentor.instrument_app(app)

# 1. SIMPLE: Health Check
@app.get("/")
def health_check():
    """
    Simple health check endpoint.
    Context: Validates app is up.
    """
    logger.info("Health check endpoint called")
    return {"status": "ok"}

# 2. INTERMEDIATE: Fibonacci with child spans
@app.get("/fibonacci/{n}")
def get_fibonacci(n: int):
    """
    Calculates Fibonacci number with manual spans for calculation steps.
    Args: n (input number)
    """
    with tracer.start_as_current_span("fibonacci_calc") as span:
        span.set_attribute("fib.n", n)
        if n < 0:
            span.record_exception(ValueError("Negative number"))
            raise HTTPException(status_code=400, detail="n must be non-negative")
        
        a, b = 0, 1
        for _ in range(n):
            a, b = b, a + b
        
        span.set_attribute("fib.result", a)
        logger.info(f"Calculated Fibonacci({n}) = {a}")
        return {"n": n, "result": a}

# 3. ADVANCED: Checkout Simulation (Distributed style logic)
@app.post("/checkout")
def checkout_simulation():
    """
    Simulates a complex checkout flow with multiple fake backend services.
    Context: Demonstrates nested spans, error handling, and attributes.
    """
    with tracer.start_as_current_span("checkout_flow") as flow_span:
        logger.info("Starting checkout process")
        
        # Step 1: Mock DB Query
        _mock_db_service()

        # Step 2: Payment Gateway (Simulate random failure)
        try:
            _mock_payment_service()
        except Exception as e:
            flow_span.set_status(trace.Status(trace.StatusCode.ERROR))
            logger.error(f"Checkout failed: {e}")
            raise HTTPException(status_code=502, detail="Payment Gateway Failed")

        # Step 3: Inventory Update
        _mock_inventory_service()
        
        flow_span.add_event("checkout_completed")
        logger.info("Checkout successful")
        return {"status": "success", "order_id": random.randint(10000, 99999)}

def _mock_db_service():
    with tracer.start_as_current_span("mock_db_query") as span:
        span.set_attribute("db.system", "postgresql")
        span.set_attribute("db.statement", "SELECT * FROM cart WHERE user_id = ?")
        time.sleep(0.1)
        logger.info("DB Query executed")

def _mock_payment_service():
    with tracer.start_as_current_span("payment_gateway") as span:
        span.set_attribute("payment.method", "credit_card")
        time.sleep(0.3)
        if random.random() < 0.2: # 20% chance of failure
            raise RuntimeError("Connection Timeout to Bank")
        logger.info("Payment processed")

def _mock_inventory_service():
    with tracer.start_as_current_span("inventory_update") as span:
        time.sleep(0.1)
        logger.info("Inventory updated")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
