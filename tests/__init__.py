import configparser

config = configparser.ConfigParser()
with open('harrie5.conf', 'r') as f:
    config.read_file(f)
