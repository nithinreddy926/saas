from app.trust.models import SourceProfile

class BotDetector:
    """
    Lightweight heuristic engine evaluating posting frequency, 
    repetition, and burst activity to output a bot_probability.
    """
    def analyze(self, profile: SourceProfile, post_context: dict) -> float:
        """
        Adjusts the bot probability based on incoming context.
        """
        bot_prob = profile.bot_probability
        
        # 1. Posting Frequency (bursts)
        time_since_last_post = post_context.get("time_since_last_post_seconds")
        if time_since_last_post is not None:
            if time_since_last_post < 2.0:
                bot_prob = min(1.0, bot_prob + 0.3)  # Highly suspicious
            elif time_since_last_post < 10.0:
                bot_prob = min(1.0, bot_prob + 0.1)  # Slightly suspicious
            else:
                # Normal human timing decreases bot probability
                bot_prob = max(0.0, bot_prob - 0.05)
                
        # 2. Content Repetition (spam)
        is_repetitive = post_context.get("is_highly_repetitive", False)
        if is_repetitive:
            bot_prob = min(1.0, bot_prob + 0.4)
            
        profile.bot_probability = bot_prob
        return bot_prob
