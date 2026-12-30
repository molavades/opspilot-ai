import math


# Calculate the dot product of two vectors.
def dot_product(a: list[float], b: list[float]) -> float:

    if not a or len(a) != len(b):

        raise ValueError("Vector dimensions must match")

    return sum(x * y for x, y in zip(a, b))


# Calculate the magnitude of a vector.
def vector_norm(vector: list[float]) -> float:

    return math.sqrt(
        sum(x ** 2 for x in vector)
    )


# Calculate cosine similarity.
def cosine_similarity(
    a: list[float],
    b: list[float]
) -> float:

    numerator = dot_product(a, b)

    denominator = vector_norm(a) * vector_norm(b)

    if denominator == 0:

        raise ValueError("Zero vector is not allowed")

    score = numerator / denominator

    # Handle small floating-point rounding errors.
    return max(-1.0, min(1.0, score))


# Calculate Euclidean distance.
def euclidean_distance(
    a: list[float],
    b: list[float]
) -> float:

    if not a or len(a) != len(b):

        raise ValueError("Vector dimensions must match")

    return math.sqrt(
        sum((x - y) ** 2 for x, y in zip(a, b))
    )


if __name__ == "__main__":

    a = [1.0, 2.0]

    b = [2.0, 4.0]

    print("Dot product:", dot_product(a, b))

    print("Cosine similarity:", cosine_similarity(a, b))

    print("Euclidean distance:", euclidean_distance(a, b))