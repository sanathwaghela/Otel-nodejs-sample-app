import logging
import os
import time
import random

from opentelemetry import trace
from opentelemetry._logs import set_logger_provider
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

# --- Configuration ---
# Get endpoint from env, default to localhost:4317 for local testing
OTLP_ENDPOINT = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:4317")
SERVICE_NAME = os.environ.get("OTEL_SERVICE_NAME", "python-otel-demo")

def configure_otel():
    """
    Configures OpenTelemetry Tracing and Logging providers.
    Context: Called at application startup.
    """
    # 1. Resource Attributes (Service Name, etc.)
    resource = Resource.create({
        "service.name": SERVICE_NAME,
        "service.instance.id": str(random.randint(1000, 9999)),
    })

    # 2. Configure Tracing
    tracer_provider = TracerProvider(resource=resource)
    trace.set_tracer_provider(tracer_provider)
    
    # Trace Exporter (gRPC)
    trace_exporter = OTLPSpanExporter(endpoint=OTLP_ENDPOINT, insecure=True)
    span_processor = BatchSpanProcessor(trace_exporter)
    tracer_provider.add_span_processor(span_processor)

    # 3. Configure Logging
    logger_provider = LoggerProvider(resource=resource)
    set_logger_provider(logger_provider)

    # Log Exporter (gRPC)
    log_exporter = OTLPLogExporter(endpoint=OTLP_ENDPOINT, insecure=True)
    log_processor = BatchLogRecordProcessor(log_exporter)
    logger_provider.add_log_record_processor(log_processor)

    # Attach OTel handler to Python's root logger
    handler = LoggingHandler(level=logging.NOTSET, logger_provider=logger_provider)
    logging.getLogger().addHandler(handler)
    logging.getLogger().setLevel(logging.INFO)

    print(f"OTel configured with endpoint: {OTLP_ENDPOINT}")


def main():
    """
    Main application loop simulation.
    Generates random traces and logs.
    """
    configure_otel()
    tracer = trace.get_tracer(__name__)
    logger = logging.getLogger(__name__)

    logger.info("Application started.")

    try:
        while True:
            # Simulate work
            with tracer.start_as_current_span("process_request") as span:
                wait_time = random.uniform(0.1, 0.5)
                span.set_attribute("request.wait_time", wait_time)
                
                logger.info(f"Processing request, taking {wait_time:.2f}s")
                time.sleep(wait_time)
                
                # Randomly create child spans
                if random.random() > 0.5:
                    with tracer.start_as_current_span("db_query") as child:
                        child.set_attribute("db.statement", "SELECT * FROM users")
                        logger.debug("Executed DB query")
                        time.sleep(0.1)

            logger.info("Request completed.")
            time.sleep(1) # Interval between requests

    except KeyboardInterrupt:
        logger.info("Application stopping...")
    except Exception as e:
        logger.error("An error occurred", exc_info=True)


if __name__ == "__main__":
    main()
