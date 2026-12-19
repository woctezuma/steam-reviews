import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest import mock

import appids
import check_correlation
import cluster_reviews
import compute_bayesian_rating
import compute_wilson_score
import describe_reviews
import download_reviews
import estimate_hype
import identify_joke_reviews

RUN_NETWORK_TESTS = os.environ.get('RUN_NETWORK_TESTS', '0') == '1'

requires_network = unittest.skipUnless(
    RUN_NETWORK_TESTS,
    'requires access to Steam/SteamSpy APIs (set RUN_NETWORK_TESTS=1 to enable)',
)


def _make_review(review_id, content, language='english', voted_up=True):
    return {
        'recommendationid': review_id,
        'author': {
            'num_games_owned': 12,
            'num_reviews': 3,
            'playtime_forever': 600,
        },
        'language': language,
        'voted_up': voted_up,
        'votes_up': 4,
        'votes_funny': 1,
        'weighted_vote_score': '0.8',
        'comment_count': 2,
        'steam_purchase': True,
        'received_for_free': False,
        'review': content,
    }


def _make_review_data():
    reviews = [
        _make_review(
            'positive-review',
            'I love this game. The controls are excellent.',
        ),
        _make_review(
            'negative-review',
            'I hate this game. The controls are awful.',
            voted_up=False,
        ),
        _make_review('joke-review', 'The cake is a lie.'),
        _make_review('french-review', 'Je adore ce jeu.', language='french'),
    ]

    return {
        'query_summary': {
            'total_reviews': 4,
            'total_positive': 3,
            'total_negative': 1,
        },
        'reviews': {
            review['recommendationid']: review
            for review in reviews
        },
    }


@requires_network
class TestDownloadReviewsMethods(unittest.TestCase):
    def test_main(self):
        self.assertTrue(
            download_reviews.main(download_reference_hidden_gems_as_well=False),
        )


@requires_network
class TestCheckCorrelationMethods(unittest.TestCase):
    def test_main(self):
        self.assertTrue(check_correlation.main())


class TestCheckCorrelationHelpers(unittest.TestCase):
    def test_get_mid_of_interval(self):
        self.assertEqual(
            check_correlation.get_mid_of_interval('1,000..5,000'),
            3000.0,
        )

    def test_get_log_list(self):
        self.assertEqual(
            check_correlation.get_log_list([0, 9, 99]),
            [0.0, 1.0, 2.0],
        )


class TestAppidsMethods(unittest.TestCase):
    def test_main(self):
        self.assertTrue(appids.main())


@requires_network
class TestClusterReviewsMethods(unittest.TestCase):
    def test_main(self):
        download_reviews.main(download_reference_hidden_gems_as_well=False)

        self.assertTrue(cluster_reviews.main(['723090']))


class TestComputeBayesianRatingMethods(unittest.TestCase):
    def test_main(self):
        self.assertTrue(compute_bayesian_rating.main())

    def test_choose_prior(self):
        observations = {
            'game_a': {'score': 0.5, 'num_votes': 10},
            'game_b': {'score': 0.7, 'num_votes': 20},
            'game_c': {'score': 0.9, 'num_votes': 60},
            'unknown': {'score': None, 'num_votes': None},
        }

        prior = compute_bayesian_rating.choose_prior(observations)

        self.assertAlmostEqual(prior['score'], 0.7)
        self.assertEqual(prior['num_votes'], 20)

    def test_compute_bayesian_score(self):
        prior = {'score': 0.7, 'num_votes': 1000}
        game = {'score': 0.5, 'num_votes': 1000}

        score = compute_bayesian_rating.compute_bayesian_score(game, prior)

        self.assertAlmostEqual(score, 0.6)

    def test_compute_bayesian_score_without_game_votes(self):
        prior = {'score': 0.7, 'num_votes': 1000}
        game = {'score': 0.5, 'num_votes': 0}

        score = compute_bayesian_rating.compute_bayesian_score(game, prior)

        self.assertAlmostEqual(score, 0.7)


class TestComputeWilsonScoreMethods(unittest.TestCase):
    def test_main(self):
        self.assertTrue(compute_wilson_score.main())

    def test_known_score(self):
        score = compute_wilson_score.compute_wilson_score(80, 20)

        self.assertAlmostEqual(score, 0.7111708344068437, places=12)

    def test_known_score_at_80_percent_confidence(self):
        score = compute_wilson_score.compute_wilson_score(80, 20, confidence=0.80)

        self.assertAlmostEqual(score, 0.7440757205903233, places=12)

    def test_all_positive_reviews(self):
        score = compute_wilson_score.compute_wilson_score(10, 0)

        self.assertAlmostEqual(score, 0.7224672001371217, places=12)

    def test_all_negative_reviews(self):
        score = compute_wilson_score.compute_wilson_score(0, 10)

        self.assertEqual(score, 0.0)

    def test_no_reviews(self):
        score = compute_wilson_score.compute_wilson_score(0, 0)

        self.assertIsNone(score)

    def test_negative_review_counts(self):
        for num_pos, num_neg in [(-1, 0), (0, -1)]:
            with self.subTest(num_pos=num_pos, num_neg=num_neg):
                with self.assertRaises(AssertionError):
                    compute_wilson_score.compute_wilson_score(num_pos, num_neg)


@requires_network
class TestDescribeReviewsMethods(unittest.TestCase):
    def test_main(self):
        download_reviews.main(download_reference_hidden_gems_as_well=False)

        self.assertTrue(describe_reviews.main(['723090']))


class TestDescribeReviewsIntegration(unittest.TestCase):
    def test_load_data(self):
        review_data = _make_review_data()
        serialized_data = json.dumps(review_data)

        with mock.patch(
            'builtins.open',
            mock.mock_open(read_data=serialized_data),
        ) as open_mock:
            loaded_data = describe_reviews.load_data('123')

        self.assertEqual(loaded_data, review_data)
        open_mock.assert_called_once_with(
            'data/review_123.json',
            encoding='utf8',
        )

    def test_aggregate_reviews(self):
        review_data = _make_review_data()

        with mock.patch.object(
            describe_reviews,
            'load_data',
            return_value=review_data,
        ), redirect_stdout(io.StringIO()):
            stats = describe_reviews.aggregate_reviews('123')

        reviews = list(review_data['reviews'].values())

        self.assertEqual(
            stats['recommendationid'],
            [review['recommendationid'] for review in reviews],
        )
        self.assertEqual(
            stats['character_count'],
            [len(review['review']) for review in reviews],
        )
        self.assertEqual(stats['sentence_count'], [2, 2, 1, 1])
        self.assertEqual(
            stats['language'],
            ['english', 'english', 'english', 'french'],
        )
        self.assertEqual(stats['voted_up'], [True, False, True, True])
        self.assertEqual(stats['num_games_owned'], [12, 12, 12, 12])
        self.assertEqual(stats['weighted_vote_score'], ['0.8'] * 4)


class TestEstimateHypeHelpers(unittest.TestCase):
    def test_get_app_id_list_from_arguments(self):
        app_ids = ['723090', '639780']

        with mock.patch('builtins.open') as open_mock:
            app_id_list = estimate_hype.get_app_id_list(app_ids)

        self.assertEqual(app_id_list, app_ids)
        open_mock.assert_not_called()

    def test_get_app_id_list_from_file(self):
        with mock.patch(
            'builtins.open',
            mock.mock_open(read_data='723090\n639780\n'),
        ) as open_mock:
            app_id_list = estimate_hype.get_app_id_list([])

        self.assertEqual(app_id_list, ['723090', '639780'])
        open_mock.assert_called_once_with('idlist.txt')

    def test_get_num_reviews(self):
        reviews = {
            'positive': ['review_a', 'review_b'],
            'negative': ['review_c'],
        }

        self.assertEqual(estimate_hype.get_num_reviews(reviews), 3)

    def test_get_hype(self):
        joke_reviews = {
            'positive': ['review_a'],
            'negative': ['review_b'],
        }
        acceptable_reviews = {
            'positive': ['review_c', 'review_d', 'review_e'],
            'negative': ['review_f'],
        }

        hype = estimate_hype.get_hype(joke_reviews, acceptable_reviews)

        self.assertAlmostEqual(hype, 1 / 3)

    def test_get_hype_without_reviews(self):
        empty_reviews = {'positive': [], 'negative': []}

        hype = estimate_hype.get_hype(empty_reviews, empty_reviews)

        self.assertEqual(hype, -1)

    def test_get_wilson_score_deviation_without_reviews(self):
        empty_reviews = {'positive': [], 'negative': []}

        deviation = estimate_hype.get_wilson_score_deviation(
            empty_reviews,
            empty_reviews,
        )

        self.assertEqual(deviation, -1)


@requires_network
class TestEstimateHypeMethods(unittest.TestCase):
    def test_main(self):
        self.assertTrue(estimate_hype.main())


@requires_network
class TestIdentifyJokeReviewsMethods(unittest.TestCase):
    def test_main(self):
        download_reviews.main(download_reference_hidden_gems_as_well=False)

        self.assertTrue(identify_joke_reviews.main(['723090']))


class TestIdentifyJokeReviewsIntegration(unittest.TestCase):
    def test_classification_pipeline(self):
        review_data = _make_review_data()

        with mock.patch.object(
            identify_joke_reviews,
            'load_data',
            return_value=review_data,
        ), redirect_stdout(io.StringIO()):
            review_dict = identify_joke_reviews.get_review_sentiment_dictionary(
                '123',
                perform_language_detection_with_google_tool=False,
            )
            acceptable, joke = identify_joke_reviews.classify_reviews(review_dict)

        self.assertEqual(
            set(review_dict['positive']),
            {'positive-review', 'joke-review'},
        )
        self.assertEqual(set(review_dict['negative']), {'negative-review'})
        self.assertEqual(
            acceptable,
            {
                'positive': {'positive-review'},
                'negative': {'negative-review'},
            },
        )
        self.assertEqual(
            joke,
            {'positive': {'joke-review'}, 'negative': set()},
        )
        self.assertEqual(review_dict['language_tag']['num_reviews'], 4)
        self.assertEqual(
            review_dict['language_tag']['num_reviews_tagged_English'],
            3,
        )
        self.assertAlmostEqual(
            review_dict['language_tag']['prct_English_tags'],
            0.75,
        )
        self.assertAlmostEqual(
            estimate_hype.get_hype(joke, acceptable),
            1 / 3,
        )
        self.assertAlmostEqual(
            estimate_hype.get_wilson_score_deviation(review_dict, acceptable),
            0.11312839506782013,
            places=12,
        )


if __name__ == '__main__':
    unittest.main()
