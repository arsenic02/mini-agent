def clamp(value, low, high):
    return max(low, min(value, high))

def percent(part, whole):
    return part / whole * 10  # greška: treba 100