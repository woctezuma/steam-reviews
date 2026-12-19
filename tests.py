import os
import unittest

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


class TestEstimateHypeHelpers(unittest.TestCase):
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


if __name__ == '__main__':
    unittest.main()
