import numpy as np
from collections import deque

class FragilityEngine:
    def __init__(self, window_size=300, ema_alpha=0.02, smoothing_alpha=0.15):
        # Pillar Buffers
        self.history_It = deque(maxlen=window_size)
        self.history_Dt = deque(maxlen=window_size)
        self.history_Rt = deque(maxlen=window_size)
        
        self.last_mid_price = None
        self.recovery_start_time = None
        self.a_base_ema = None
        self.ema_alpha = ema_alpha
        
        # Refinement: Proper initialization for smoothing
        self.current_smoothed_cfi = None
        self.smoothing_alpha = smoothing_alpha

    def process_snapshot(self, trades, depth_data):
        bids = np.array(depth_data.get("bids", []), dtype=float)
        asks = np.array(depth_data.get("asks", []), dtype=float)
        if bids.size == 0 or asks.size == 0: return None

        event_time = depth_data.get("E", 0)
        mid_price = (bids[0, 0] + asks[0, 0]) / 2.0
        if self.last_mid_price is None: self.last_mid_price = mid_price

        # 1. Corridor Area (A_t)
        corridor = mid_price * 0.001
        a_t = bids[bids[:, 0] >= mid_price - corridor][:, 1].sum() + \
              asks[asks[:, 0] <= mid_price + corridor][:, 1].sum()

        # 2. EMA Baseline (EMA-based structural baseline)
        if self.a_base_ema is None: self.a_base_ema = a_t
        else: self.a_base_ema = (self.ema_alpha * a_t) + (1 - self.ema_alpha) * self.a_base_ema

        # 3. Pillar 1 & 2: Flow (F_t) and Impact (I_t) with Gating
        v_t = sum(float(t["q"]) * (1 if not t["m"] else -1) for t in trades)
        f_t = abs(v_t) / (a_t + 1e-6)
        
        strain = abs(np.log(mid_price / self.last_mid_price))
        
        # Refinement: Threshold gating to ignore micro-jitter
        flow_threshold = 1e-4 
        i_t = strain / (f_t + 1e-4) if f_t > flow_threshold else 0.0

        # 4. Pillar 3: Depletion (D_t)
        d_t = max(0.0, 1.0 - (a_t / (self.a_base_ema + 1e-6)))

        # 5. Pillar 4: Recovery Lag (R_t) - Refined Reset Logic
        # If we hit the healing threshold, reset BEFORE recording r_t
        if self.recovery_start_time is not None and a_t >= 0.9 * self.a_base_ema:
            self.recovery_start_time = None
            r_t = 0
        elif a_t < 0.7 * self.a_base_ema:
            if self.recovery_start_time is None: 
                self.recovery_start_time = event_time
            r_t = max(0, event_time - self.recovery_start_time)
        elif self.recovery_start_time is not None:
            r_t = max(0, event_time - self.recovery_start_time)
        else:
            r_t = 0

        # Update State & History
        self.last_mid_price = mid_price
        self.history_It.append(i_t)
        self.history_Dt.append(d_t)
        self.history_Rt.append(r_t)

        # 6. Final Composite Fragility Index
        raw_cfi = self.calculate_cfi(i_t, d_t, r_t)
        
        # Refinement: Initializing smoothed CFI with first raw reading
        if self.current_smoothed_cfi is None:
            self.current_smoothed_cfi = raw_cfi
        else:
            self.current_smoothed_cfi = (self.smoothing_alpha * raw_cfi) + \
                                        (1 - self.smoothing_alpha) * self.current_smoothed_cfi

        return {
            "mid_price": mid_price,
            "f_t": f_t, "i_t": i_t, "d_t": d_t, "r_t": r_t,
            "cfi": self.current_smoothed_cfi
        }

    def calculate_cfi(self, i_t, d_t, r_t):
        def get_stable_z(value, history):
            if len(history) < 20: return 0.0
            arr = np.asarray(history, dtype=float)
            
            # Refinement: Relative Sigma Floor (Scales with the metric)
            # Prevents Z-score explosions in quiet markets
            mu = arr.mean()
            sigma = max(arr.std(), 1e-6, 0.05 * abs(mu))
            
            z = (value - mu) / sigma
            return np.clip(z, -3, 3)

        zi = get_stable_z(i_t, self.history_It)
        zd = get_stable_z(d_t, self.history_Dt)
        zr = get_stable_z(r_t, self.history_Rt)

        # Weighted Sum: 40% Impact, 40% Depletion, 20% Recovery Lag
        raw_score = (0.4 * zi) + (0.4 * zd) + (0.2 * zr)
        
        # Map [-2, 2] Z-sum to [0, 100] scale
        normalized = (raw_score + 2.0) / 4.0 * 100.0
        return float(np.clip(normalized, 0, 100))