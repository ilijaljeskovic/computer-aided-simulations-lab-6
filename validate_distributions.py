import math
import random
from statistics import NormalDist

from distributions import generate_lognormal


# Parameters used for the log-normal distribution.
# These are the actual mean and standard deviation, as expected by
# generate_lognormal().
MU = 10.0
SIGMA = 3.0

# Number of values used in the validation tests.
SAMPLE_SIZE = 10000

# The independence test divides values into five groups.
NUMBER_OF_BINS = 5


def convert_to_normal_parameters(mu, sigma):
    """Convert actual log-normal mean and standard deviation to normal parameters."""

    sigma_normal = math.sqrt(math.log(1 + (sigma / mu) ** 2))
    mu_normal = math.log(mu) - (sigma_normal ** 2) / 2

    return mu_normal, sigma_normal


def lognormal_cdf(value, mu_normal, sigma_normal):
    """Calculate the theoretical CDF of the log-normal distribution."""

    if value <= 0:
        return 0.0

    # A log-normal variable with zero standard deviation is constant.
    if sigma_normal == 0:
        if value < math.exp(mu_normal):
            return 0.0
        return 1.0

    z = (math.log(value) - mu_normal) / sigma_normal

    # The error function gives the CDF of the standard normal distribution.
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def test_goodness_of_fit(samples, mu, sigma):
    """Compare the empirical CDF with the theoretical log-normal CDF.

    This is the one-sample Kolmogorov-Smirnov goodness-of-fit test.
    The theoretical distribution parameters are fixed in advance.
    """

    mu_normal, sigma_normal = convert_to_normal_parameters(mu, sigma)

    sorted_samples = sorted(samples)
    number_of_samples = len(sorted_samples)

    largest_difference = 0.0

    # At every sorted sample, compare the theoretical CDF with the
    # empirical CDF immediately before and immediately after that sample.
    for i in range(number_of_samples):
        theoretical_value = lognormal_cdf(
            sorted_samples[i], mu_normal, sigma_normal
        )

        empirical_before = i / number_of_samples
        empirical_after = (i + 1) / number_of_samples

        difference_before = abs(theoretical_value - empirical_before)
        difference_after = abs(empirical_after - theoretical_value)

        if difference_before > largest_difference:
            largest_difference = difference_before

        if difference_after > largest_difference:
            largest_difference = difference_after

    # Approximate 5% critical value for the two-sided KS test.
    critical_value = 1.36 / math.sqrt(number_of_samples)

    print("GOODNESS-OF-FIT TEST")
    print("KS statistic:", round(largest_difference, 5))
    print("5% critical value:", round(critical_value, 5))

    if largest_difference <= critical_value:
        print("Result: PASS - the sample is consistent with the target distribution.")
        return True

    print("Result: FAIL - the sample does not fit the target distribution well enough.")
    return False


def find_bin(value, boundaries):
    """Return the bin number containing a value."""

    bin_number = 0

    while bin_number < len(boundaries) and value > boundaries[bin_number]:
        bin_number += 1

    return bin_number


def test_independence(samples, mu, sigma):
    """Test whether consecutive log-normal samples are independent.

    A chi-square test of independence is applied to pairs of consecutive
    samples. Non-overlapping pairs are used so that the pairs do not share
    observations.
    """

    mu_normal, sigma_normal = convert_to_normal_parameters(mu, sigma)

    # Create theoretical quantile boundaries. Each bin has probability 1/5.
    # This gives enough observations in every bin for the chi-square test.
    normal_distribution = NormalDist()
    boundaries = []

    for i in range(1, NUMBER_OF_BINS):
        probability = i / NUMBER_OF_BINS
        normal_quantile = normal_distribution.inv_cdf(probability)
        lognormal_quantile = math.exp(
            mu_normal + sigma_normal * normal_quantile
        )
        boundaries.append(lognormal_quantile)

    # Create a table. Rows contain the bin of the first value in a pair,
    # and columns contain the bin of the second value.
    observed = []

    for i in range(NUMBER_OF_BINS):
        observed.append([0] * NUMBER_OF_BINS)

    number_of_pairs = 0

    # Use (0, 1), (2, 3), (4, 5), etc. so pairs do not overlap.
    for i in range(0, len(samples) - 1, 2):
        first_bin = find_bin(samples[i], boundaries)
        second_bin = find_bin(samples[i + 1], boundaries)

        observed[first_bin][second_bin] += 1
        number_of_pairs += 1

    # Calculate the total count in every row and every column.
    row_totals = [0] * NUMBER_OF_BINS
    column_totals = [0] * NUMBER_OF_BINS

    for row in range(NUMBER_OF_BINS):
        for column in range(NUMBER_OF_BINS):
            row_totals[row] += observed[row][column]
            column_totals[column] += observed[row][column]

    # Calculate the chi-square statistic.
    chi_square = 0.0

    for row in range(NUMBER_OF_BINS):
        for column in range(NUMBER_OF_BINS):
            expected = (row_totals[row] * column_totals[column]) / number_of_pairs

            difference = observed[row][column] - expected
            chi_square += (difference ** 2) / expected

    # There are (5 - 1) * (5 - 1) = 16 degrees of freedom.
    # 26.30 is the 5% critical value of the chi-square distribution
    # with 16 degrees of freedom.
    critical_value = 26.30

    print("\nINDEPENDENCE TEST")
    print("Chi-square statistic:", round(chi_square, 5))
    print("5% critical value:", critical_value)

    if chi_square <= critical_value:
        print("Result: PASS - there is no evidence of dependence between consecutive samples.")
        return True

    print("Result: FAIL - the test found evidence of dependence between consecutive samples.")
    return False


def main():
    # Set a seed so that the results can be reproduced.
    random.seed(12345)

    # Generate one sample set and use it for both tests.
    samples = []

    for i in range(SAMPLE_SIZE):
        samples.append(generate_lognormal(MU, SIGMA))

    print("Number of generated samples:", len(samples))
    print("Target mean:", MU)
    print("Target standard deviation:", SIGMA)
    print()

    goodness_of_fit_passed = test_goodness_of_fit(samples, MU, SIGMA)
    independence_passed = test_independence(samples, MU, SIGMA)

    print("\nSUMMARY")

    if goodness_of_fit_passed and independence_passed:
        print("Both validation tests passed.")
    else:
        print("At least one validation test failed.")


if __name__ == "__main__":
    main()
