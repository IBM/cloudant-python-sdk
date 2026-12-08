# coding: utf-8

# © Copyright IBM Corporation 2026.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from unittest.mock import patch

from ibm_cloud_sdk_core import DetailedResponse
from conftest import MockClientBaseCase
from ibmcloudant.features.pagination import _DOCS_KEY_ERROR, _MAX_LIMIT, PagerType, Pagination

OPERATION = 'ibmcloudant.cloudant_v1.CloudantV1.post_index_info'

def make_result(bookmark, total_rows=10):
  return DetailedResponse(response={
    'bookmark': bookmark,
    'total_rows': total_rows,
    'search_indexes': [],
    'view_indexes': [],
  })

class TestIndexInfoPagination(MockClientBaseCase):

  def test_pages_follow_bookmark_as_start_key(self):
    responses = [make_result('ddoc2'), make_result('ddoc4'), make_result(None)]
    with patch(OPERATION, side_effect=responses) as mock_op:
      pages = list(Pagination.new_pagination(self.client, PagerType.POST_INDEX_INFO, db='testdb', limit=2).pages())
    self.assertEqual(len(pages), 3, 'There should be a page per response.')
    for page in pages:
      self.assertEqual(len(page), 1, 'Each page should have a single result.')
    self.assertEqual(pages[0][0].bookmark, 'ddoc2')
    calls = mock_op.call_args_list
    self.assertEqual(len(calls), 3)
    self.assertNotIn('start_key', calls[0].kwargs)
    self.assertEqual(calls[1].kwargs['start_key'], 'ddoc2')
    self.assertEqual(calls[2].kwargs['start_key'], 'ddoc4')
    for call in calls:
      self.assertEqual(call.kwargs['limit'], 2, 'The limit should be the page size, with no n+1.')
      self.assertEqual(call.kwargs['db'], 'testdb')

  def test_empty_bookmark_ends_pagination(self):
    for bookmark in (None, ''):
      with self.subTest(bookmark):
        with patch(OPERATION, side_effect=[make_result(bookmark)]) as mock_op:
          pager = Pagination.new_pagination(self.client, PagerType.POST_INDEX_INFO, db='testdb').pager()
          self.assertTrue(pager.has_next())
          self.assertEqual(len(pager.get_next()), 1)
          self.assertFalse(pager.has_next())
          self.assertEqual(mock_op.call_count, 1)

  def test_default_limit(self):
    with patch(OPERATION, side_effect=[make_result(None)]) as mock_op:
      Pagination.new_pagination(self.client, PagerType.POST_INDEX_INFO, db='testdb').pager().get_all()
    self.assertEqual(mock_op.call_args.kwargs['limit'], _MAX_LIMIT)

  def test_get_all(self):
    responses = [make_result('ddoc2'), make_result(None)]
    with patch(OPERATION, side_effect=responses):
      rows = Pagination.new_pagination(self.client, PagerType.POST_INDEX_INFO, db='testdb', limit=2).pager().get_all()
    self.assertEqual(len(rows), 2)

  def test_skip_removed_for_subsequent_page(self):
    responses = [make_result('ddoc2'), make_result(None)]
    with patch(OPERATION, side_effect=responses) as mock_op:
      pager = Pagination.new_pagination(self.client, PagerType.POST_INDEX_INFO, db='testdb', limit=2, skip=1).pager()
      self.assertEqual(pager._iterator._next_page_opts['skip'], 1, 'The skip option should be 1 for the first page')
      pager.get_next()
      self.assertIsNone(pager._iterator._next_page_opts.get('skip'), 'The skip option should be absent for the next page')
      pager.get_next()
    calls = mock_op.call_args_list
    self.assertEqual(calls[0].kwargs['skip'], 1)
    self.assertNotIn('skip', calls[1].kwargs)

  def test_start_key_used_on_first_page_only(self):
    responses = [make_result('ddoc9'), make_result(None)]
    with patch(OPERATION, side_effect=responses) as mock_op:
      list(Pagination.new_pagination(self.client, PagerType.POST_INDEX_INFO, db='testdb', start_key='ddoc5').pages())
    calls = mock_op.call_args_list
    self.assertEqual(calls[0].kwargs['start_key'], 'ddoc5')
    self.assertEqual(calls[1].kwargs['start_key'], 'ddoc9')

  def test_key_invalid(self):
    with self.assertRaisesRegex(ValueError, f'The option \'key\' is invalid when using pagination. {_DOCS_KEY_ERROR}'):
      Pagination.new_pagination(None, PagerType.POST_INDEX_INFO, key='a')

  def test_keys_invalid(self):
    with self.assertRaisesRegex(ValueError, 'The option \'keys\' is invalid when using pagination.'):
      Pagination.new_pagination(None, PagerType.POST_INDEX_INFO, keys=['a', 'b'])
