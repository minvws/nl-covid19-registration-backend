from app.harrie5.config import config

with open('harrie5.conf', 'r') as f:
    config.read_file(f)
