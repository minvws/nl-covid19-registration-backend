# Testing with Harrie5/Zeiko (last updated: 25/03/2021)

For testing Harrie 5 we either define integration tests, or unittests. To run either, 2 commands are available: `make itests` and `make utests`. Please make sure your test is in the appropriate folder.

### Current overall coverage: 46% 

# Unit tests
Unit tests, testing components independently of other components, should be fast white/gray box tests.

### Coverage
- Goal: 75%
- Current: 31% 

# Integration tests
The integration tests have been created to test the workings of modules in combination with external services. To do so we have defined mock services in the `mock_services` folder. Each of these services should be defined in the `compose-template.yml` so that it is initiated on call of the `composer` fixture.

### Coverage
- Goal: 50%
- Current: 36%

### Defined Mock services
The currently defined mock services are explained below:

- Harrie-4 mock:
    - Accessible through communication with port: `8765`

- Backend database:
    - Accessible through fixture: `backend_db`

As the mock services are fixtures, they should be used as parameter in your test in order to start the containers. An example of such tests:
```python
import pytest

def test_harrie4_service(composer, harrie4_session):
    expected_value = 'value'
    resp = harrie4_session.request('METHOD', 'URI')
    assert resp['key'] == expected_value

def test_backend_db(backend_db):
    """
        code to test the backend db.
    """
```

### Fixtures
Other useful fixtures:
- `harrie4_session`: send unverified SSL requests to the mocked harrie-4 mock.

### Creating Mock services
To create a mock service you need to take the following steps:
- Create a subfolder in the mock_services folder
- Define your mock service within.
- Create a Dockerfile exposing and initiating your service
- Add your service to the `itests/compose-template.yml`
- If necessary, add the required environment variables to the `itets/create-docker-compose.sh` file.

