# 🛡️ LOB Fragility Monitor
### *Real-Time Monitoring of Brittle Liquidity Regimes in BTC/USDT*

**LOB Fragility Monitor** is a real-time monitoring tool designed to identify brittle liquidity states in the BTC/USDT order book. Rather than forecasting price direction, the system quantifies the relationship between aggressive flow, price displacement, and liquidity resilience to identify periods where the book is prone to non-linear slippage.

---

## 🏗️ Conceptual Framework: Stress & Strain
The system uses an engineering-inspired analogy to model order book behavior:


- **Market Stress:** modeled as **Flow Pressure ($F_t$)** — the density of aggressive taker volume relative to available corridor depth.
- **Market Strain:** reflected in the **Impact Coefficient ($I_t$)** — the realized mid-price displacement per unit of flow.

By jointly monitoring flow pressure, price impact, depletion, and recovery behavior, the engine identifies transitions from **Elastic Regimes** (where the book absorbs flow with limited impact) to **Brittle Regimes** (where liquidity thins and recovery slows).

---

## 📊 The 4 Pillars of the Fragility Engine
The system computes a **Composite Fragility Index (CFI)** by aggregating four core microstructure metrics:

1. **Flow Pressure ($F_t$):** normalized aggressive taker volume relative to 0.1% corridor liquidity.
2. **Impact Coefficient ($I_t$):** a gated measure of mid-price displacement per unit of flow, designed to suppress low-flow micro-jitter.
3. **Liquidity Depletion ($D_t$):** the normalized shortfall of real-time corridor depth relative to its **5-minute EMA baseline**.
4. **Recovery Lag ($R_t$):** an active timer tracking how long the book remains below 90% of baseline depth after a liquidity shock.

### Composite Fragility Index (CFI)
The CFI is a 0–100 regime indicator computed via a weighted Z-score aggregation:

$$
CFI = \text{Clip}\left(\frac{0.4 \cdot Z(I_t) + 0.4 \cdot Z(D_t) + 0.2 \cdot Z(R_t) + 2}{4} \cdot 100, 0, 100\right)
$$

Z-scores are stabilized with a relative variance floor and clipping to reduce spurious spikes during quiet periods.

---

## 🤖 AI Narrative Layer
The system includes a subordinated **LLM-based Inspector (Claude Sonnet)** that produces short operator-style notes from the quant engine’s output. This layer summarizes the current liquidity regime in plain language without introducing directional bias or replacing the underlying analytics.

---

## 🚀 Technical Architecture & Setup

### Architecture
- **Core Engine:** single-pass quantitative processor using rolling `deque` buffers
- **Normalization:** dynamic Z-score stabilization with outlier clipping
- **Interface:** Streamlit terminal with Plotly-based visualization

### Installation
```bash
pip install -r requirements.txt
```

### Configuration
Create a `.env` file in the project root:

```bash
ANTHROPIC_API_KEY=your_api_key_here
```

### Run
```bash
streamlit run app.py
```

Select a recorded event from `/data/raw/` and click **Start** to begin deterministic replay analysis.

---

## 🔮 Future Development
- **Multi-exchange monitoring:** identify fragility contagion between Binance and related spot/perpetual venues
- **Adaptive thresholding:** tune EMA and regime thresholds across volatility environments
- **Expanded resilience metrics:** incorporate cancellation intensity and ghost-liquidity behavior into the depletion pillar

---

Developed for **Quantihack 2026** as a market microstructure monitoring prototype.
