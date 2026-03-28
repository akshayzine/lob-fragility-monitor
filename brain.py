import os
import anthropic
from dotenv import load_dotenv

load_dotenv()

class StructuralInspector:
    def __init__(self):
        self.api_key = os.getenv("ANTHROPIC_API_KEY")
        self.enabled = bool(self.api_key)
        
        if self.enabled:
            self.client = anthropic.Anthropic(api_key=self.api_key)
            self.model = "claude-sonnet-4-6" 
        else:
            self.client = None

        # SYSTEM CONTEXT: The Project DNA (Hardcoded instructions)
        self.system_instructions = """
        ROLE: Senior Market Microstructure Risk Inspector.
        PROJECT: LOB Fragility Monitor.
        
        MATHEMATICAL FRAMEWORK:
        - Flow Pressure (F_t): External force/Stress applied to the book.
        - Impact Coefficient (I_t): Material compliance/Brittleness.
        - Depletion (D_t): Structural thinning/Fatigue.
        - Recovery Lag (R_t): Temporal damping/Resilience.
        
        LOGIC RULES:
        1. High Depletion + Low Impact = The book is 'hollow' but currently elastic.
        2. High Depletion + High Impact = The book is 'brittle'; high risk of price gaps.
        3. Increasing Recovery Lag = Resilience is failing; the market is 'fatigued'.
        4. If readings are contradictory, describe the state as 'transitional' or 'ambiguous'.
        """

    def get_assessment(self, current, prev=None):
        if not self.enabled:
            return "Inspector Log: AI context layer offline; displaying quantitative metrics only."

        # Calculate Velocity Context
        velocity_note = "Current state is stable."
        if prev:
            diff = current['cfi'] - prev['cfi']
            if diff > 10: velocity_note = f"CFI rising sharply from {prev['cfi']:.1f} to {current['cfi']:.1f}."
            elif diff < -10: velocity_note = f"CFI falling sharply from {prev['cfi']:.1f} to {current['cfi']:.1f}."

        user_prompt = f"""
        {velocity_note}
        
        LIVE METRICS:
        - Pressure (F_t): {current['f_t']:.4f}
        - Impact (I_t): {current['i_t']:.4f}
        - Depletion (D_t): {current['d_t']:.1%}
        - Recovery Lag (R_t): {current['r_t']}ms
        - Composite Index (CFI): {current['cfi']:.1f}/100

        TASK: Write exactly one 25-35 word sentence summarizing the regime, the primary driver, and the resilience implication. 
        Use engineering terms: 'elastic', 'brittle', 'fatigued', 'depleted'. 
        No trading advice. No drama unless CFI > 90.
        """

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=80,
                temperature=0,
                system=self.system_instructions, # This is where the context lives
                messages=[{"role": "user", "content": user_prompt}]
            )
            return response.content[0].text.strip()
        except Exception:
            return "Inspector Log: AI assessment temporarily unavailable; monitoring raw structural metrics."