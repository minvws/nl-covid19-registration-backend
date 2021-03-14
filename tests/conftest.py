from app.harrie5.config import config

# TODO: For all files read other config file if harrie5-test.conf exists. (Which probably should exists...)
with open('harrie5.conf', 'r') as conf:
    config.read_file(conf)
