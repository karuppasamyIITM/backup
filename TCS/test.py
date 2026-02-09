import logging

# Configure logging
log_file = "execution_log1.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(log_file)],
)

logging.StreamHandler(sys.stdout)


