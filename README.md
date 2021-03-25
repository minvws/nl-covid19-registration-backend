# Harrie-5 aka Zeiko
Data enrichment, validation and data transfer between secure and insecure zone.


What it does now:

* Receive vaccination, administer and enrich
* Administrant creation (from witvis, administrant.py, can be run standalone)


What it might do in the future:

* Administrant request creation


## Requirements

* Python >= 3.8.5

## Installation

```bash
# When using virtualenv
make venv
make requirements
make config
```

## Unit testing
To start testing you need to make sure pytest and testcontainers have been installed (defined in requirements-dev.txt, use `make requirements-dev`). In order to start testing you 
also need to install the harrie5 app locally. This is done by executing the command `make local_install`.

You can run 3 types of tests: all tests, integration tests & unittests. Respectively:

```bash
make test
make itests
make utests
```

## Running

```bash
./run.sh
```