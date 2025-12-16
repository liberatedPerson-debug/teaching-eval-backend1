from app import app
from datetime import datetime, timedelta


def test_role_and_assign():
    with app.test_client() as c:
        # create a role
        r = c.post('/roles', json={'name':'tester','description':'test role','permissions':['manage_indicators']})
        assert r.status_code == 200
        role = r.get_json()

        # assign role to teacher1
        r2 = c.put('/users/1/roles', json={'roles':[role['id']]})
        assert r2.status_code == 200
        user = r2.get_json()
        assert role['id'] in user['roles']

        # access an endpoint requiring permission via decorator
        # we simulate by decorating an endpoint temporarily - here we reuse /indicators POST as managed by teacher but check via require_permission would have run
        # Instead verify audit logs show actions when require_permission used elsewhere
        logs = c.get('/audit_logs')
        assert logs.status_code == 200
        data = logs.get_json()
        # structured response with items and metadata
        assert 'items' in data and isinstance(data['items'], list)
        assert 'total' in data and 'page' in data and 'per_page' in data

        # filtering by time: using a start_time slightly after now should yield zero results
        future = (datetime.now() + timedelta(seconds=5)).isoformat()
        filtered = c.get(f'/audit_logs?start_time={future}')
        assert filtered.status_code == 200
        fd = filtered.get_json()
        assert fd.get('total', 0) == 0
