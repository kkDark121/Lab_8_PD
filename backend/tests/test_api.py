import os
import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from backend.main import create_app

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.url = 'sqlite:///' + (Path(self.tmp.name)/'test.db').as_posix()
        self.app = create_app(self.url, seed=True)
        self.client = TestClient(self.app)
        self.client.__enter__()
        login = self.client.post('/api/login', json={'username':os.getenv('ADMIN_USERNAME','admin'), 'password':os.getenv('ADMIN_PASSWORD','StyleShopDemo123!')})
        self.assertEqual(login.status_code, 200)
        self.headers = {'Authorization': 'Bearer '+login.json()['access_token']}
    def tearDown(self):
        self.client.__exit__(None,None,None)
        self.tmp.cleanup()
    def request(self, method, path, payload=None):
        return self.client.request(method, '/api/'+path, headers=self.headers, json=payload)
    def create(self, resource, body):
        response=self.request('POST',resource,body)
        self.assertEqual(response.status_code,201,response.text)
        return response.json()['id']
    def test_authentication(self):
        self.assertEqual(self.client.get('/api/products').status_code,401)
        self.assertEqual(self.client.post('/api/login',json={'username':'admin','password':'wrong'}).status_code,401)
        self.assertEqual(self.request('GET','products').status_code,200)
        self.assertEqual(self.request('POST','logout').status_code,200)
        self.assertEqual(self.request('GET','products').status_code,401)
    def test_crud_all_five_resources(self):
        p={'name':'Тестова куртка','size':'M','price_uah':1500,'stock':3}
        pid=self.create('products',p)
        c={'full_name':'Тестовий клієнт','email':'crud@example.test'}
        cid=self.create('customers',c)
        o={'customer_id':cid,'status':'New','address':'Тестова адреса'}
        oid=self.create('orders',o)
        i={'order_id':oid,'product_id':pid,'quantity':1,'unit_price_uah':1500}
        iid=self.create('order_items',i)
        pay={'order_id':oid,'amount_uah':1500,'method':'Cash','status':'Pending'}
        payid=self.create('payments',pay)
        resources=[('products',pid,p,{'stock':5}),('customers',cid,c,{'full_name':'Оновлено'}),('orders',oid,o,{'status':'Confirmed'}),('order_items',iid,i,{'quantity':2}),('payments',payid,pay,{'status':'Paid'})]
        for name,id_,body,change in resources:
            with self.subTest(resource=name):
                self.assertEqual(self.request('GET',name).status_code,200)
                self.assertEqual(self.request('GET',f'{name}/{id_}').json()['id'],id_)
                response=self.request('PUT',f'{name}/{id_}',body|change)
                self.assertEqual(response.status_code,200,response.text)
                for key,val in change.items(): self.assertEqual(response.json()[key],val)
        for name,id_,_,_ in reversed(resources):
            self.assertEqual(self.request('DELETE',f'{name}/{id_}').status_code,200)
            self.assertEqual(self.request('GET',f'{name}/{id_}').status_code,404)
    def test_validation(self):
        for payload in [{'name':' ','size':'M','price_uah':10,'stock':1},{'name':'X','size':'M','price_uah':-1,'stock':1},{'name':'X','size':'NO','price_uah':10,'stock':1}]:
            self.assertEqual(self.request('POST','products',payload).status_code,422)
        self.assertEqual(self.request('POST','customers',{'full_name':'X','email':'bad'}).status_code,422)
        self.assertEqual(self.request('GET','products?page=0').status_code,422)
    def test_integrity(self):
        self.assertEqual(self.request('POST','customers',{'full_name':'X','email':'anna@example.test'}).status_code,409)
        self.assertEqual(self.request('POST','orders',{'customer_id':999999,'status':'New','address':'X'}).status_code,409)
        self.assertEqual(self.request('DELETE','products/1').status_code,409)
        self.assertEqual(self.request('POST','order_items',{'order_id':1,'product_id':1,'quantity':1,'unit_price_uah':599}).status_code,409)
    def test_seed_filter_pagination_and_docs(self):
        self.assertEqual(self.request('GET','products?limit=2&page=2').json()['total'],4)
        self.assertEqual(len(self.request('GET','products?limit=2&page=2').json()['items']),2)
        self.assertEqual(self.request('GET','products?q=Classic').json()['total'],1)
        self.assertEqual(self.request('GET','orders?status=Confirmed').json()['total'],1)
        self.assertEqual(self.request('GET','products/999999').status_code,404)
        schema=self.client.get('/openapi.json').json()
        self.assertIn('post',schema['paths']['/api/products'])
        self.assertEqual(self.client.get('/').status_code,200)
        # Idempotent migration: reopening same database must not duplicate seed.
        with TestClient(create_app(self.url,seed=True)) as reopened:
            token=reopened.post('/api/login',json={'username':os.getenv('ADMIN_USERNAME','admin'),'password':os.getenv('ADMIN_PASSWORD','StyleShopDemo123!')}).json()['access_token']
            self.assertEqual(reopened.get('/api/products',headers={'Authorization':'Bearer '+token}).json()['total'],4)

if __name__=='__main__': unittest.main()
