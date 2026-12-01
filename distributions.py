import numpy as np
import random
import math


def generate_cooking_and_eating_time(mu_cook, sigma_cook, mu_eat, sigma_eat):
    '''takes as arguement actual mu and 
    sigma of the lognormal not of the underlying normal distribution'''

    u1=random.random()
    u2=random.random()

    z1=math.sqrt(-2 * math.log(u1))*math.cos(2*math.pi*u2)
    z2=math.sqrt(-2 * math.log(u1))*math.sin(2*math.pi*u2)
    sigma_cook_normal = math.sqrt(math.log(1 + (sigma_cook / mu_cook)**2))
    mu_cook_normal = math.log(mu_cook) - sigma_cook_normal**2 / 2

    sigma_eat_normal = math.sqrt(math.log(1 + (sigma_eat / mu_eat)**2))
    mu_eat_normal = math.log(mu_eat) - sigma_eat_normal**2 / 2

    x1 = math.exp(mu_cook_normal + sigma_cook_normal * z1)
    x2 = math.exp(mu_eat_normal + sigma_eat_normal * z2)
    
    return x1,x2

def generate_interarrival_time(mu):
    return random.expovariate(1/mu)

def generate_shopping_time(mu, sigma):
    u1=random.random()
    u2=random.random()

    z=math.sqrt(-2 * math.log(u1))*math.cos(2*math.pi*u2)
    sigma_normal = math.sqrt(math.log(1 + (sigma / mu)**2))
    mu_normal = math.log(mu) - sigma_normal**2 / 2

    x = math.exp(mu_normal + sigma_normal * z)
    return x

