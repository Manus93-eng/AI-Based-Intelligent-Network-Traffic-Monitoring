
from collections import deque
import pandas as pd
import statistics as st

FEATURES = [
    'packet_size',
    'interarrival_time',
    'packet_rate',
    'rolling_mean_iat',
    'rolling_std_iat',
    'rolling_mean_size',
    'rolling_std_size'
]


class Extractor:

    def __init__(self, window=5):
        self.window = window
        self.previous = {}
        self.history = {}

    def reset(self, device):
        self.previous.pop(device, None)
        self.history.pop(device, None)

    def update(self, device, now, size):

        prev = self.previous.get(device)
        self.previous[device] = now

        if prev is None or now <= prev:
            return None

        dt = now - prev

        h = self.history.setdefault(
            device, deque(maxlen=self.window)
        )

        h.append((dt, size))

        a, b = zip(*h)

        return pd.DataFrame([[
            size,
            dt,
            1 / dt,
            st.mean(a),
            st.stdev(a) if len(a) > 1 else 0,
            st.mean(b),
            st.stdev(b) if len(b) > 1 else 0
        ]], columns=FEATURES)
