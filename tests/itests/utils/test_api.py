from requests.exceptions import MissingSchema, HTTPError
import json
from app.harrie5.utils.api import HarrieSession
from app.harrie5.config import config
import pytest

HARRIE4_LOCATION = "https://127.0.0.1:8765/"

@pytest.fixture
def setup_config():
    original = config['DEFAULT']['harrie4_host']
    config['DEFAULT']['harrie4_host'] = HARRIE4_LOCATION
    yield
    config['DEFAULT']['harrie4_host'] = original

def make_get(harrie4_session, path):
    return harrie4_session().request("GET", path)

def test_join(setup_config):
    sess = HarrieSession()
    assert sess.join("") == HARRIE4_LOCATION
    assert sess.join("//////////////////////////////////endpoint") == HARRIE4_LOCATION + "endpoint"
    assert sess.join("//////endpoint1///////endpoint2") == HARRIE4_LOCATION + "endpoint1/endpoint2"
    assert sess.join("endpoint") == HARRIE4_LOCATION + "endpoint"
    assert sess.join("/endpoint1/endpoint2") == HARRIE4_LOCATION + "endpoint1/endpoint2"
    assert sess.join("/endpoint/////////////////////////////") == HARRIE4_LOCATION + "endpoint/"

def test_invalid_request_empty_host():
    original = config['DEFAULT']['harrie4_host']
    config['DEFAULT']['harrie4_host'] = ""
    sess = HarrieSession()
    with pytest.raises(MissingSchema):
        sess.request("GET", "inspection_request")
    config['DEFAULT']['harrie4_host'] = original

def test_invalid_request_wrong_host():
    original = config['DEFAULT']['harrie4_host']
    config['DEFAULT']['harrie4_host'] = "https://example.com/"
    sess = HarrieSession()
    with pytest.raises(HTTPError):
        sess.request("GET", "inspection_request")
    config['DEFAULT']['harrie4_host'] = original

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_invalid_endpoint(harrie4_session):
    with pytest.raises(HTTPError):
        make_get(harrie4_session, "silly_endpoint_name")

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_non_200_response(harrie4_session):
    assert make_get(harrie4_session, "response_code/201") is None

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_bad_response(harrie4_session):
    with pytest.raises(HTTPError) as ex:
        make_get(harrie4_session, "response_code/403")
        assert "403" in ex.message

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_valid_endpoint_no_json(harrie4_session):
    resp = make_get(harrie4_session, "response_code/200")
    assert resp == b"200"

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_valid_endpoint_json(harrie4_session):
    dic = make_get(harrie4_session, "inspection_request")
    assert dic['id']

@pytest.mark.filterwarnings("ignore::urllib3.exceptions.InsecureRequestWarning::")
def test_bad_response_with_body(harrie4_session):
    body = {
        "code": 500,
        "error": "test"
    }
    with pytest.raises(HTTPError) as ex:
        harrie4_session().post("echo?code=500", json.dumps(body))
        assert json.dumps(body) in str(ex)
        assert "500" in str(ex)
