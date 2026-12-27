ROWS_PER_QUERY = 500


def batches(values):
    values = list(values)
    for start in range(0, len(values), ROWS_PER_QUERY):
        yield values[start:start + ROWS_PER_QUERY]
