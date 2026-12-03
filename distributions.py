import random
import math


def check_lognormal_parameters(mu, sigma):
    """Check the actual mean and standard deviation of a log-normal variable."""

    if mu <= 0:
        raise ValueError("The mean of a log-normal distribution must be positive.")

    if sigma < 0:
        raise ValueError("The standard deviation cannot be negative.")


def generate_2lognormal(mu_cook, sigma_cook, mu_eat, sigma_eat):
    """Generate two independent log-normal values.

    The inputs are the actual means and standard deviations, not the
    parameters of the underlying normal distributions.
    """

    check_lognormal_parameters(mu_cook, sigma_cook)
    check_lognormal_parameters(mu_eat, sigma_eat)

    # Generate two independent standard normal values using Box-Muller.
    u1 = 1.0 - random.random()
    u2 = random.random()

    z1 = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)
    z2 = math.sqrt(-2 * math.log(u1)) * math.sin(2 * math.pi * u2)

    # Convert the actual cooking mean and standard deviation to the
    # parameters of the underlying normal distribution.
    sigma_cook_normal = math.sqrt(math.log(1 + (sigma_cook / mu_cook) ** 2))
    mu_cook_normal = math.log(mu_cook) - sigma_cook_normal ** 2 / 2

    # Do the same conversion for the eating time.
    sigma_eat_normal = math.sqrt(math.log(1 + (sigma_eat / mu_eat) ** 2))
    mu_eat_normal = math.log(mu_eat) - sigma_eat_normal ** 2 / 2

    x1 = math.exp(mu_cook_normal + sigma_cook_normal * z1)
    x2 = math.exp(mu_eat_normal + sigma_eat_normal * z2)

    return x1, x2


def generate_exponential(mu):
    """Generate an exponential value with the given mean using a uniform value."""

    if mu <= 0:
        raise ValueError("The mean of an exponential distribution must be positive.")

    # Generate a uniform value in the interval (0, 1].
    # The subtraction makes sure that the value is never exactly zero,
    # so that its logarithm is always defined.
    u = 1.0 - random.random()

    # Apply the inverse CDF formula for an exponential distribution.
    x = -mu * math.log(u)

    return x


def generate_lognormal(mu, sigma):
    """Generate a log-normal value using its actual mean and standard deviation."""

    check_lognormal_parameters(mu, sigma)

    # Generate one standard normal value using Box-Muller.
    u1 = 1.0 - random.random()
    u2 = random.random()

    z = math.sqrt(-2 * math.log(u1)) * math.cos(2 * math.pi * u2)

    # Convert the actual mean and standard deviation to normal parameters.
    sigma_normal = math.sqrt(math.log(1 + (sigma / mu) ** 2))
    mu_normal = math.log(mu) - sigma_normal ** 2 / 2

    x = math.exp(mu_normal + sigma_normal * z)

    return x


def generate_compound_poisson(lambda_rate, mu_jump, time=1.0):
    """Generate a compound Poisson value with exponential jump sizes.

    lambda_rate is the average number of jumps per unit of time.
    mu_jump is the mean of each exponential jump size.
    time is the length of the interval being simulated.

    The result is the sum of all jump sizes in that interval.
    """

    if lambda_rate < 0:
        raise ValueError("The Poisson rate cannot be negative.")

    if mu_jump <= 0:
        raise ValueError("The mean jump size must be positive.")

    if time < 0:
        raise ValueError("Time cannot be negative.")

    # The Poisson parameter is the average number of jumps in this interval.
    a = lambda_rate * time

    # Generate the number of jumps using the product-of-uniforms method.
    # This follows the procedure from the assignment:
    # n = 0 and q = 1
    # generate a uniform value and multiply it by q
    # if q is below exp(-a), the number of jumps is n
    # otherwise increase n and repeat
    n = 0
    q = 1.0
    threshold = math.exp(-a)

    while True:
        u = random.random()
        q = q * u

        if q < threshold:
            number_of_jumps = n
            break

        n = n + 1

    # Each jump has an exponential distribution.
    # Generate every jump separately and add the values together.
    total = 0.0

    for i in range(number_of_jumps):
        jump = generate_exponential(mu_jump)
        total = total + jump

    # If there were no jumps, total remains equal to zero.
    return total


def generate_beta_2_2():
    """Generate a value from a Beta(2, 2) distribution.

    The middle value of three independent Uniform(0, 1) values has a
    Beta(2, 2) distribution.
    """

    values = [random.random(), random.random(), random.random()]
    values.sort()

    return values[1]
