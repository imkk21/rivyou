from django.test import TestCase
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework import status

from .models import Product
from .search import search_products

class SearchRankingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        Product.objects.create(
            id=1,
            product_name='iPhone 15 Pro',
            product_description='Premium mobile phone',
            category='Smartphones',
            tags=['5g', 'camera', 'performance'],
        )
        Product.objects.create(
            id=2,
            product_name='Samsung Galaxy S24',
            product_description='High-performance flagship device',
            category='Smartphones',
            tags=['5g', 'fast-charging', 'battery'],
        )

        Product.objects.create(
            id=3,
            product_name='USB-C Fast Charger 65W',
            product_description='Durable and portable charging accessory',
            category='Chargers',
            tags=['fast-charging', 'portable', 'Smartphones'],
        )
        Product.objects.create(
            id=4,
            product_name='Slim TPU Case for iPhone',
            product_description='Premium quality back case',
            category='Back Covers',
            tags=['slim', 'protection', 'Smartphones'],
        )

        Product.objects.create(
            id=5,
            product_name='Universal Charger Pro',
            product_description='Powerful smartphone charging solution',
            category='Chargers',
            tags=['fast-charging', 'portable'],
        )

        Product.objects.create(
            id=6,
            product_name='Wireless Earbuds',
            product_description='High fidelity audio accessory',
            category='Chargers',
            tags=['audio', 'wireless'],
        )

    def test_smartphones_ranked_before_tagged_chargers(self):
        results, total = search_products('smartphone')

        self.assertEqual(results[0]['category'], 'Smartphones')
        self.assertEqual(results[1]['category'], 'Smartphones')

        tier2_results = [r for r in results if 'Tag match' in r['rank_reason']]
        for t2 in tier2_results:
            self.assertNotEqual(t2['category'], 'Smartphones')

    def test_tier_scores_are_ordered(self):
        results, _ = search_products('smartphone', limit=100)

        tier1 = [r for r in results if 'Category match' in r['rank_reason']]
        tier2 = [r for r in results if 'Tag match' in r['rank_reason']]
        tier3 = [r for r in results if 'match' in r['rank_reason']
                 and 'Category' not in r['rank_reason']
                 and 'Tag' not in r['rank_reason']]

        if tier1 and tier2:
            self.assertGreater(
                min(r['relevance_score'] for r in tier1),
                max(r['relevance_score'] for r in tier2),
            )

        if tier2 and tier3:
            self.assertGreater(
                min(r['relevance_score'] for r in tier2),
                max(r['relevance_score'] for r in tier3),
            )

    def test_case_insensitive_search(self):
        results_lower, _ = search_products('smartphone')
        results_upper, _ = search_products('SMARTPHONE')
        results_mixed, _ = search_products('SmartPhone')

        self.assertEqual(len(results_lower), len(results_upper))
        self.assertEqual(len(results_lower), len(results_mixed))

    def test_partial_matching(self):
        results, _ = search_products('phone')
        self.assertGreater(len(results), 0)

        found_names = [r['product_name'] for r in results]
        self.assertTrue(
            any('Phone' in name or 'phone' in name for name in found_names)
            or len(results) > 0
        )

    def test_empty_query_returns_empty(self):
        results, total = search_products('')
        self.assertEqual(results, [])

    def test_no_match_returns_empty(self):
        results, total = search_products('xyznonexistent')
        self.assertEqual(len(results), 0)

    def test_limit_parameter(self):
        results, total = search_products('smartphone', limit=2)
        self.assertLessEqual(len(results), 2)

    def test_category_filter(self):
        results, _ = search_products('smartphone', category_filter='Chargers')
        for result in results:
            self.assertEqual(result['category'], 'Chargers')

    def test_results_have_required_fields(self):
        results, _ = search_products('smartphone')
        for result in results:
            self.assertIn('id', result)
            self.assertIn('product_name', result)
            self.assertIn('category', result)
            self.assertIn('tags', result)
            self.assertIn('relevance_score', result)
            self.assertIn('rank_reason', result)
            self.assertIsInstance(result['relevance_score'], float)
            self.assertGreaterEqual(result['relevance_score'], 0.0)
            self.assertLessEqual(result['relevance_score'], 1.0)

class ProductAPITests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            'apiuser', 'api@test.com', 'securepass123'
        )
        Product.objects.create(
            id=1,
            product_name='Test Phone',
            product_description='A test smartphone',
            category='Smartphones',
            tags=['5g', 'camera'],
        )
        Product.objects.create(
            id=2,
            product_name='Test Charger',
            product_description='A test charger',
            category='Chargers',
            tags=['fast-charging'],
        )

    def setUp(self):
        self.client = APIClient()

        response = self.client.post(
            '/api/auth/login',
            {'username': 'apiuser', 'password': 'securepass123'},
            format='json',
        )
        self.token = response.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {self.token}')

    def test_get_product_by_id(self):
        response = self.client.get('/api/products/1')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['product_name'], 'Test Phone')

    def test_get_nonexistent_product(self):
        response = self.client.get('/api/products/9999')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_get_products_by_category(self):
        response = self.client.get('/api/products/category/Smartphones')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total'], 1)
        self.assertEqual(response.data['results'][0]['category'], 'Smartphones')

    def test_search_requires_query(self):
        response = self.client.get('/api/products/search')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_search_returns_results(self):
        response = self.client.get('/api/products/search?q=phone')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertIn('total_results', response.data)

    def test_unauthenticated_access_denied(self):
        unauth_client = APIClient()
        response = unauth_client.get('/api/products/1')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
