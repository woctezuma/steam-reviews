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


class TestComputeWilsonScoreMethods(unittest.TestCase):
    def test_main(self):
        self.assertTrue(compute_wilson_score.main())


@requires_network
class TestDescribeReviewsMethods(unittest.TestCase):
    def test_main(self):
        download_reviews.main(download_reference_hidden_gems_as_well=False)

        self.assertTrue(describe_reviews.main(['723090']))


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
