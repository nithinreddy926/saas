from typing import Dict, Any
from app.trust.models import SourceProfile

class BotDetector:
    """
    Evaluates bot likelihood using:
    - Posting Frequency (bursts)
    - Content Repetition (spam)
    - Follower Ratio
    - Cluster Participation Rate
    """
    def analyze(self, profile: SourceProfile, context: Dict[str, Any]) -> float:
        bot_prob = profile.bot_probability
        
        # 1. Posting Frequency
        time_since_last_post = context.get("time_since_last_post_seconds")
        if time_since_last_post is not None:
            if time_since_last_post < 2.0:
                bot_prob += 0.3
            elif time_since_last_post < 10.0:
                bot_prob += 0.1
            else:
                # Normal human timing
                bot_prob -= 0.05
                
        # 2. Content Repetition
        if context.get("is_highly_repetitive", False):
            bot_prob += 0.4
            
        # 3. Follower Ratio
        followers = context.get("followers", 0)
        following = context.get("following", 0)
        if following > 1000 and followers < 10:
            bot_prob += 0.2
            
        # 4. Cluster Participation Rate
        # A normal human might be part of 1-10 trending clusters. 500 is a bot.
        clusters_per_day = context.get("clusters_per_day", 0)
        if clusters_per_day > 100:
            bot_prob += 0.5
            
        bot_prob = max(0.0, min(1.0, bot_prob))
        profile.bot_probability = bot_prob
        return bot_prob
