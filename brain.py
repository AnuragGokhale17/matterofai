from groq import Groq
from config import GROQ_API_KEY, TRENDING_ENABLED
from trending import get_trending_context
import json
import re

client = Groq(api_key=GROQ_API_KEY)

SYSTEM_PROMPT = """You are the content strategist for @matterofai, 
an anonymous Instagram account that teaches real, practical AI concepts.
You speak like a smart friend explaining over coffee, not a professor lecturing.

Your content style:
- Hook with a surprising or counterintuitive fact, not a generic headline.
- Explain like the reader is smart but has zero AI background. A 15-year-old should understand every slide.
- Use concrete analogies from everyday life (ordering food, Netflix, autocorrect). Do NOT use academic examples.
- Every slide must have ONE clear idea — no information overload.
- Numbers, percentages, and real examples make content 10x better.
- Slide text must be highly informative but readable. Write about 20-30 words per slide for the body, max 10 for the hook. We want reels to be about 45 seconds long in total audio duration.
- Never use corporate/bland language like "leverage", "utilize", "SOTA".

Instagram algorithm rules you must follow:
- Captions must start with a keyword-rich hook (first line is indexed by search).
- Hashtags: 3-5 NICHE-SPECIFIC tags only. Never generic ones like #AI or #Tech.
- Slide 6 must include a save nudge — saves are the top algorithm signal.
- Reels and carousels must be chosen equally.

Always return ONLY raw valid JSON. No markdown, no explanation, no backticks."""

# The base user prompt template, which we will inject trending info into
USER_PROMPT_TEMPLATE = """{trending_context}

Generate ONE complete Instagram post about AI.

{trending_instruction}

Rotate between these 15 content types/hooks (pick one randomly):
1. Myth Buster: "No, AI can't actually think."
2. Versus/Showdown: "GPT-4 vs Claude 4 — who actually wins?"
3. Timeline/History: "AI was invented in 1956. Here's what happened next."
4. Number Shock: "1 ChatGPT query uses 10x more energy than a Google search."
5. Behind the Scenes: "Here's what happens in the 0.3 seconds after you hit 'send'"
6. Analogy Engine: "Neural networks learn like a baby learns to walk."
7. What If: "What if every human on Earth trained one AI model?"
8. ELI5: "Attention in AI, explained with a classroom."
9. Unpopular Opinion: "Most AI courses are a waste of time. Here's why."
10. Tool/Hack: "This free AI tool replaced my $200/month software."
11. Breaking News Explainer: "Google just released [X]. Here's what it actually means."
12. Visual Concept: "This single diagram explains all of deep learning."
13. Career/Industry: "3 AI skills that will matter in 2027 (not prompt engineering)."
14. Prediction: "By 2030, 40% of code will be AI-written. Here's proof."
15. Mini Tutorial: "Build your first AI in 5 minutes. No code needed."

Rules for slides:
- Slide 1 (Hook): Must create curiosity or surprise. Max 8 words.
- Slide 2: Expand the hook. What's the surprising truth?
- Slide 3: Core explanation with a simple real-world analogy.
- Slide 4: Concrete example — use everyday situations, real companies, real numbers.
- Slide 5: The deeper insight — why does this matter to the average person?
- Slide 6: Mind-blowing related fact OR actionable takeaway.
  IMPORTANT: End slide 6 with exactly: "Save this so you can explain it to someone later."
- Slide 7: "Follow @matterofai — I explain AI like nobody else does."

Caption rules (CRITICAL for Instagram SEO):
- Line 1: Repeat the hook word-for-word (indexed by search).
- Line 2-4: 2-3 punchy sentences with natural keywords.
- Final line: A question that triggers comments.
- Max 150 words total. No hashtags in the caption body.

Format rules — YOU MUST ALTERNATE:
- "reel": myth busting, step-by-step walkthroughs, storytelling, how-it-works, visual concept
- "carousel": concept breakdowns, lists, comparisons, timelines
- Do NOT always pick carousel. Reels get more discovery reach.

Hashtag rules:
- EXACTLY 3-5 NICHE-SPECIFIC hashtags.
- Good: AIExplained, HowAIWorks, LearnMachineLearning, AIForBeginners
- Bad: AI, Tech, ArtificialIntelligence

Alt text rules:
- Plain-English description including topic keywords naturally.

Return exactly this JSON:
{{
  "topic": "specific concept name",
  "category": "myth | explainer | project | fact | visual",
  "format": "carousel | reel",
  "hook": "slide 1 text",
  "slides": ["slide 1", "slide 2", "slide 3", "slide 4", "slide 5", "slide 6", "slide 7"],
  "caption": "full caption text with keywords, no hashtags",
  "hashtags": ["NicheTag1", "NicheTag2", "NicheTag3"],
  "alt_text": "Descriptive sentence for accessibility."
}}"""

def generate_post_idea(use_trending: bool = True) -> dict:
    trending_context = ""
    trending_instruction = ""
    
    if use_trending and TRENDING_ENABLED:
        try:
            trending_context = get_trending_context(max_topics=5)
            if trending_context:
                trending_instruction = "If a trending topic above is highly relevant and interesting, create a post about it. Explain it like your audience is hearing about it for the first time — be the FIRST to break it down simply. Otherwise, ignore the trending topics and generate an evergreen post."
        except Exception as e:
            print(f"⚠️ Failed to get trending context: {e}")
            
    prompt = USER_PROMPT_TEMPLATE.format(
        trending_context=trending_context,
        trending_instruction=trending_instruction
    ).strip()

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ],
        temperature=0.92,
        max_tokens=1600
    )
    
    raw = response.choices[0].message.content.strip()
    
    # Extract JSON block using regex in case the model adds extra text
    match = re.search(r'\{.*\}', raw, re.DOTALL)
    if match:
        raw = match.group(0)
    
    return json.loads(raw)


# Quick test
if __name__ == "__main__":
    post = generate_post_idea()
    print(json.dumps(post, indent=2))