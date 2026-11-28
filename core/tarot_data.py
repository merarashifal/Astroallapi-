"""
Tarot Deck Master Catalog (Rider-Waite-Smith 78-Card Canon)
Contains:
- 22 Major Arcana
- 56 Minor Arcana (Wands, Cups, Swords, Pentacles)
Each card includes:
- id, name, suit, number, element, astrology
- upright (keywords, general, love, career, yes_no)
- reversed (keywords, general, love, career, yes_no)
- image_url (standard high-res card art)
"""

BASE_IMG_URL = "https://raw.githubusercontent.com/tusharsinghal/tarot-assets/main/cards"

MAJOR_ARCANA = [
    {
        "id": 0, "name": "The Fool", "suit": "Major Arcana", "number": 0, "element": "Air", "astrology": "Uranus",
        "upright": {
            "keywords": ["New beginnings", "Innocence", "Spontaneity", "Free spirit", "Leap of faith"],
            "general": "The Fool represents new beginnings, limitless potential, and an open heart embracing the unknown. You are on the verge of an unexpected and exciting adventure.",
            "love": "Exciting romantic starts, spontaneous connections, and playful flirtation unburdened by past baggage.",
            "career": "Innovative career leap, fresh entrepreneurial venture, or boldly pivoting to follow your true passion.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Recklessness", "Risk-taking", "Hesitation", "Naivety", "Foolishness"],
            "general": "Reckless impulsivity or holding back out of fear. Ensure you look carefully before leaping into unfamiliar territory.",
            "love": "Impulsive romantic decisions or fear of commitment leading to missed emotional connections.",
            "career": "Uncalculated workplace risks, premature career moves, or stagnation due to irrational doubt.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m00.jpg"
    },
    {
        "id": 1, "name": "The Magician", "suit": "Major Arcana", "number": 1, "element": "Air", "astrology": "Mercury",
        "upright": {
            "keywords": ["Manifestation", "Resourcefulness", "Power", "Skill", "Inspired action"],
            "general": "The Magician signifies mastering your external world through focused willpower and intention. You possess every resource and skill needed to turn dreams into reality.",
            "love": "Magnetic charisma, proactive pursuit in love, and powerful manifestation of a fulfilling relationship.",
            "career": "Peak professional competence, successful pitch or project execution, and mastering your trade.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Illusion", "Manipulation", "Wasted talent", "Untapped potential", "Trickery"],
            "general": "Beware of deceptive facades or letting your inherent talents languish unused.",
            "love": "Misaligned intentions, charm used manipulatively, or insincerity in romantic interactions.",
            "career": "Stalled initiatives, impostor syndrome, or ethical shortcuts undermining credibility.",
            "yes_no": "Maybe"
        },
        "image_url": f"{BASE_IMG_URL}/m01.jpg"
    },
    {
        "id": 2, "name": "The High Priestess", "suit": "Major Arcana", "number": 2, "element": "Water", "astrology": "Moon",
        "upright": {
            "keywords": ["Intuition", "Sacred knowledge", "Subconscious", "Mystery", "Divine feminine"],
            "general": "The High Priestess beckons you to look beyond surface appearances and trust your intuitive inner voice. Mysteries are unfolding in silence.",
            "love": "Deep, soulful spiritual bond, unspoken mutual understanding, and sensual mystery in connection.",
            "career": "Relying on instinct in business deals, uncovering hidden corporate intelligence, and quiet strategic brilliance.",
            "yes_no": "Maybe"
        },
        "reversed": {
            "keywords": ["Ignored intuition", "Secrets revealed", "Superficiality", "Emotional repression", "Hidden agendas"],
            "general": "Suppressing your gut instincts or overlooking critical warning signs beneath the surface.",
            "love": "Secrets, emotional distance, or inability to trust your intuition regarding a partner's sincerity.",
            "career": "Gossip, hidden office politics, or ignoring warning signs about an alliance.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m02.jpg"
    },
    {
        "id": 3, "name": "The Empress", "suit": "Major Arcana", "number": 3, "element": "Earth", "astrology": "Venus",
        "upright": {
            "keywords": ["Abundance", "Fertility", "Nurturing", "Sensuality", "Creativity"],
            "general": "The Empress radiates supreme fertility, flourishing growth, maternal warmth, and earthly indulgence. Your creative and material life is blossoming.",
            "love": "Deep affection, unconditional warmth, deepening partnership, and flourishing romantic harmony.",
            "career": "Abundant harvest from past efforts, creative expansion, and nurturing thriving business ideas.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Creative block", "Dependence", "Smothering", "Emptiness", "Neglect"],
            "general": "Creative burnout, neglecting self-care, or over-giving at your own physical expense.",
            "love": "Over-possessiveness, emotional clinginess, or feeling neglected in romantic dynamics.",
            "career": "Stagnant creative projects, financial drain, or disharmony in the workspace.",
            "yes_no": "Maybe"
        },
        "image_url": f"{BASE_IMG_URL}/m03.jpg"
    },
    {
        "id": 4, "name": "The Emperor", "suit": "Major Arcana", "number": 4, "element": "Fire", "astrology": "Aries",
        "upright": {
            "keywords": ["Authority", "Structure", "Stability", "Father figure", "Leadership"],
            "general": "The Emperor embodies disciplined leadership, solid foundational structure, and commanding authority. Success through strategic order.",
            "love": "A protective, reliable partner offering long-term stability and unwavering loyalty.",
            "career": "Promotions, commanding leadership roles, clear strategic vision, and corporate stability.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Tyranny", "Rigidity", "Lack of discipline", "Abuse of power", "Chaos"],
            "general": "Inflexibility, micromanagement, or a total breakdown of order and disciplined routines.",
            "love": "Controlling behavior, emotional coldness, or power struggles damaging mutual respect.",
            "career": "Bureaucratic roadblocks, conflicts with authoritative superiors, or ineffective management.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m04.jpg"
    },
    {
        "id": 5, "name": "The Hierophant", "suit": "Major Arcana", "number": 5, "element": "Earth", "astrology": "Taurus",
        "upright": {
            "keywords": ["Tradition", "Spiritual wisdom", "Institutions", "Mentorship", "Conformity"],
            "general": "The Hierophant points to sacred traditions, structured belief systems, formal education, and ethical mentorship.",
            "love": "Traditional commitment, marriage, shared moral values, and honoring relationship vows.",
            "career": "Working effectively within established institutions, seeking a trusted mentor, or institutional success.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Rebellion", "Unconventional beliefs", "Dogma", "Challenging status quo", "Restriction"],
            "general": "Breaking away from outdated dogma, seeking unconventional paths, and thinking for yourself.",
            "love": "Unconventional relationship models, questioning outdated expectations, or moral incompatibility.",
            "career": "Challenging corporate dogma, freelancing, or leaving rigid institutions for autonomy.",
            "yes_no": "Maybe"
        },
        "image_url": f"{BASE_IMG_URL}/m05.jpg"
    },
    {
        "id": 6, "name": "The Lovers", "suit": "Major Arcana", "number": 6, "element": "Air", "astrology": "Gemini",
        "upright": {
            "keywords": ["Love", "Harmony", "Values alignment", "Soulmate connection", "Key choices"],
            "general": "The Lovers symbolizes soul connection, divine unity, and choices made from profound alignment with your core values.",
            "love": "Deep mutual attraction, soulmate synergy, open vulnerability, and romantic fulfillment.",
            "career": "Fruitful business partnership, ethical decisions aligned with personal integrity, and creative synergy.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Disharmony", "Misalignment", "Conflict", "Indecision", "Broken values"],
            "general": "Inner conflict between heart and mind, or facing the consequences of an ill-considered choice.",
            "love": "Communication breakdown, diverging values, infidelity, or growing emotional disconnection.",
            "career": "Business partner conflicts, misaligned operational ethics, or painful workplace dilemmas.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m06.jpg"
    },
    {
        "id": 7, "name": "The Chariot", "suit": "Major Arcana", "number": 7, "element": "Water", "astrology": "Cancer",
        "upright": {
            "keywords": ["Determination", "Victory", "Willpower", "Drive", "Overcoming obstacles"],
            "general": "The Chariot heralds triumph through resolute determination, disciplined focus, and steering opposing forces toward victory.",
            "love": "Overcoming romantic obstacles together with unwavering drive and shared purpose.",
            "career": "Decisive victory over competitors, rapid professional advancement, and relentless drive.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Lack of control", "Aggression", "Directionless", "Obstacles", "Burnout"],
            "general": "Spinning wheels without progress, aggressive outbursts, or feeling hijacked by external circumstances.",
            "love": "Forcing relationship outcomes prematurely, emotional turbulence, or loss of mutual direction.",
            "career": "Reckless ambition leading to costly missteps, loss of project momentum, or burnout.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m07.jpg"
    },
    {
        "id": 8, "name": "Strength", "suit": "Major Arcana", "number": 8, "element": "Fire", "astrology": "Leo",
        "upright": {
            "keywords": ["Courage", "Gentle persuasion", "Inner fortitude", "Compassion", "Patience"],
            "general": "Strength represents mastering the animalistic impulses of fear and pride through gentle compassion, patience, and supreme moral courage.",
            "love": "Taming emotional defensiveness with patience, deep loyalty, and tender unconditional acceptance.",
            "career": "Diplomacy under pressure, gracefully resolving workplace hostility, and persistent resilience.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Self-doubt", "Weakness", "Raw emotion", "Insecurity", "Low energy"],
            "general": "Succumbing to self-doubt, reactive impulsivity, or feeling emotionally and physically drained.",
            "love": "Insecurity eroding trust, reactive jealousy, or feeling inadequate in partnership.",
            "career": "Imposter syndrome, backing down from challenges, or yielding control to aggressive colleagues.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m08.jpg"
    },
    {
        "id": 9, "name": "The Hermit", "suit": "Major Arcana", "number": 9, "element": "Earth", "astrology": "Virgo",
        "upright": {
            "keywords": ["Soul-searching", "Introspection", "Inner guidance", "Solitude", "Wisdom"],
            "general": "The Hermit invites you to step back from worldly noise, illuminate your internal truth, and seek wise counsel within.",
            "love": "Taking time to understand your own emotional needs, or connecting deeply on an intellectual and spiritual level.",
            "career": "Deep research, strategic contemplation, consulting a seasoned mentor, and long-term planning.",
            "yes_no": "Maybe"
        },
        "reversed": {
            "keywords": ["Isolation", "Loneliness", "Withdrawal", "Paranoia", "Refusal of guidance"],
            "general": "Excessive isolation turning into antisocial loneliness, or refusing necessary assistance from others.",
            "love": "Emotional shutdown, shutting out your partner, or protracted romantic isolation.",
            "career": "Siloed work causing costly misunderstandings, detachment from team goals, or isolation.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m09.jpg"
    },
    {
        "id": 10, "name": "Wheel of Fortune", "suit": "Major Arcana", "number": 10, "element": "Fire", "astrology": "Jupiter",
        "upright": {
            "keywords": ["Good luck", "Karma", "Life cycles", "Destiny", "Turning point"],
            "general": "The Wheel of Fortune signifies favorable karmic turning points, unexpected fortunate events, and cycles shifting in your favor.",
            "love": "Fated meetings, unexpected positive relationship breakthroughs, and serendipitous romance.",
            "career": "Windfall opportunities, lucky professional breaks, and upward career momentum.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Bad luck", "Resisting change", "Negative cycles", "Delays", "Setbacks"],
            "general": "Temporary setbacks and testing cycles. Recognize that what goes down will inevitably turn back up.",
            "love": "Unfavorable timing, external pressures testing love, or repeating past toxic patterns.",
            "career": "Temporary financial downtrends, unexpected project delays, or shifting market tides.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m10.jpg"
    },
    {
        "id": 11, "name": "Justice", "suit": "Major Arcana", "number": 11, "element": "Air", "astrology": "Libra",
        "upright": {
            "keywords": ["Fairness", "Truth", "Cause and effect", "Law", "Integrity"],
            "general": "Justice brings absolute clarity, impartiality, and karmic equilibrium. Truth will prevail and fair results will be awarded.",
            "love": "Equal give-and-take, honesty, resolution of disputes with fairness, and legal marriage contracts.",
            "career": "Favorable legal outcomes, transparent contracts, fair compensation, and corporate accountability.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Dishonesty", "Unfairness", "Lack of accountability", "Legal bias", "Biased decisions"],
            "general": "Unfair treatment, dishonesty, or avoiding accountability for past actions.",
            "love": "Deceit, imbalance in emotional contribution, or blaming the partner unfairly.",
            "career": "Contract disputes, unfair performance evaluations, or unethical workplace behavior.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m11.jpg"
    },
    {
        "id": 12, "name": "The Hanged Man", "suit": "Major Arcana", "number": 12, "element": "Water", "astrology": "Neptune",
        "upright": {
            "keywords": ["Pause", "Surrender", "New perspective", "Sacrifice", "Letting go"],
            "general": "The Hanged Man asks for conscious surrender, voluntary pause, and seeing the world upside down to gain profound insight.",
            "love": "Letting go of rigid expectations, pausing to understand your partner's viewpoint, and peaceful patience.",
            "career": "Stepping back from immediate hustle, rethinking long-term strategy, and sacrificing short-term gain.",
            "yes_no": "Maybe"
        },
        "reversed": {
            "keywords": ["Stalling", "Pointless sacrifice", "Resistance", "Martyrdom", "Delay"],
            "general": "Senseless delay, playing the martyr, or stubbornly resisting needed shifts in mindset.",
            "love": "Staying in a dead-end relationship out of fear, or making unnecessary personal sacrifices.",
            "career": "Career stagnation caused by indecision, futile effort on doomed projects, or procrastination.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m12.jpg"
    },
    {
        "id": 13, "name": "Death", "suit": "Major Arcana", "number": 13, "element": "Water", "astrology": "Scorpio",
        "upright": {
            "keywords": ["Transformation", "Endings", "Transition", "New beginnings", "Rebirth"],
            "general": "Death heralds the closing of a major life chapter and the fertile ground for rebirth. Shed the old skin to allow new life to flourish.",
            "love": "Ending unhealthy relationship patterns, parting ways peacefully, or profound transformation into a deeper bond.",
            "career": "Leaving a stagnant job, closing outdated ventures, and rising into an empowering new professional phase.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Fear of change", "Holding on", "Stagnation", "Decay", "Resistance"],
            "general": "Clinging desperately to what has already expired, resulting in emotional stagnation.",
            "love": "Dragging out an incompatible relationship out of sheer terror of being alone.",
            "career": "Staying in an unfulfilling job, refusing modern industry shifts, and dragging feet.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m13.jpg"
    },
    {
        "id": 14, "name": "Temperance", "suit": "Major Arcana", "number": 14, "element": "Fire", "astrology": "Sagittarius",
        "upright": {
            "keywords": ["Balance", "Moderation", "Patience", "Purpose", "Harmony"],
            "general": "Temperance brings divine alchemy, peaceful moderation, and blending opposing elements into harmonious synthesis.",
            "love": "Mutual respect, emotional calm, balanced compromise, and enduring romantic peace.",
            "career": "Smooth collaboration, balanced workload, steady long-term financial growth, and diplomatic tact.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Imbalance", "Excess", "Impatience", "Discord", "Extremes"],
            "general": "Overindulgence, emotional extremes, or clashing elements needing urgent realignment.",
            "love": "Heated arguments, lack of compromise, emotional drama, or one-sided sacrifice.",
            "career": "Burnout, poor work-life balance, friction with coworkers, or financial overspending.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m14.jpg"
    },
    {
        "id": 15, "name": "The Devil", "suit": "Major Arcana", "number": 15, "element": "Earth", "astrology": "Capricorn",
        "upright": {
            "keywords": ["Shadow self", "Attachment", "Addiction", "Restriction", "Materialism"],
            "general": "The Devil exposes unhealthy attachments, toxic habits, and the illusion of entrapment. You hold the key to unlock your own chains.",
            "love": "Obsessive attraction, codependency, lust overriding emotional respect, and toxic patterns.",
            "career": "Trapped in a toxic corporate environment for money, unethical practices, or career burnout.",
            "yes_no": "No"
        },
        "reversed": {
            "keywords": ["Freedom", "Breaking chains", "Reclaiming power", "Overcoming addiction", "Awakening"],
            "general": "Severing toxic bonds, shattering illusions, and boldly reclaiming your sovereignty.",
            "love": "Walking away from a manipulative partner, healing from codependency, and emotional liberation.",
            "career": "Leaving toxic workplaces, regaining autonomy, and prioritizing wellness over hollow status.",
            "yes_no": "Yes"
        },
        "image_url": f"{BASE_IMG_URL}/m15.jpg"
    },
    {
        "id": 16, "name": "The Tower", "suit": "Major Arcana", "number": 16, "element": "Fire", "astrology": "Mars",
        "upright": {
            "keywords": ["Sudden shock", "Upheaval", "Awakening", "Chaos", "Revelation"],
            "general": "Lightning strikes the false structures of life. The sudden collapse of delusions clears the ground for unshakable truth.",
            "love": "Sudden romantic revelation, unexpected breakup of fragile foundations, or shattering illusions.",
            "career": "Unexpected corporate restructuring, business disruptions, or sudden loss forcing a necessary pivot.",
            "yes_no": "No"
        },
        "reversed": {
            "keywords": ["Averting disaster", "Delaying inevitable", "Fear of suffering", "Internal crisis", "Rebuilding"],
            "general": "Dodging a major bullet or desperately clinging to a failing structure that must collapse.",
            "love": "Sweeping relationship red flags under the rug, or gradually processing a past heartbreak.",
            "career": "Surviving layoffs, managing damages, or rebuilding after a professional setback.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m16.jpg"
    },
    {
        "id": 17, "name": "The Star", "suit": "Major Arcana", "number": 17, "element": "Air", "astrology": "Aquarius",
        "upright": {
            "keywords": ["Hope", "Faith", "Inspiration", "Healing", "Serenity"],
            "general": "The Star pours refreshing cosmic hope and divine inspiration upon your path. After the storm, peace and renewal reign supreme.",
            "love": "Renewed faith in romance, healing old heart wounds, and serene emotional connection.",
            "career": "Inspiring professional breakthrough, artistic recognition, and optimistic long-term prospects.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Hopelessness", "Despair", "Discouragement", "Cynicism", "Lack of faith"],
            "general": "Temporary loss of faith, feeling cynical, or struggling to see the light at the end of the tunnel.",
            "love": "Feeling unlovable, focusing on past wounds, or despairing about romantic prospects.",
            "career": "Pessimism regarding career advancement, creative exhaustion, or feeling uninspired.",
            "yes_no": "Maybe"
        },
        "image_url": f"{BASE_IMG_URL}/m17.jpg"
    },
    {
        "id": 18, "name": "The Moon", "suit": "Major Arcana", "number": 18, "element": "Water", "astrology": "Pisces",
        "upright": {
            "keywords": ["Illusion", "Fear", "Anxiety", "Subconscious", "Intuition"],
            "general": "The Moon reveals a shadowy landscape of illusions, deep anxieties, and distorted perceptions. Things are not what they seem in the dark.",
            "love": "Misunderstandings, hidden insecurities, deception, or emotional ambiguity in romance.",
            "career": "Unclear contracts, deceptive colleagues, or lack of factual clarity in business deals.",
            "yes_no": "No"
        },
        "reversed": {
            "keywords": ["Truth unveiled", "Release of fear", "Clarity", "Overcoming anxiety", "Unmasking"],
            "general": "The veil of deception lifts. Hidden truths come to light and lingering anxieties dissolve.",
            "love": "Unmasking deception, finding clarity about a partner's true feelings, and emotional relief.",
            "career": "Clarification of confusing workplace situations, uncovering hidden facts, and restoring confidence.",
            "yes_no": "Yes"
        },
        "image_url": f"{BASE_IMG_URL}/m18.jpg"
    },
    {
        "id": 19, "name": "The Sun", "suit": "Major Arcana", "number": 19, "element": "Fire", "astrology": "Sun",
        "upright": {
            "keywords": ["Joy", "Success", "Celebration", "Positivity", "Vitality"],
            "general": "The Sun is the most radiant card in the deck, beaming unabashed joy, triumphant success, glowing health, and boundless vitality.",
            "love": "Pure romantic happiness, blissful celebration, vibrant mutual adoration, and marriage.",
            "career": "Rousing success, promotions, high honors, thriving profits, and radiant leadership.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Temporary gloom", "Over-optimism", "Clouded joy", "Delayed success", "Ego"],
            "general": "Slight clouds obscuring the sun; joy is delayed or muted, but never extinguished.",
            "love": "Minor misunderstandings, feeling taken for granted, or unrealistic romantic expectations.",
            "career": "Delayed recognition, overconfidence in financial bets, or minor project hurdles.",
            "yes_no": "Yes"
        },
        "image_url": f"{BASE_IMG_URL}/m19.jpg"
    },
    {
        "id": 20, "name": "Judgement", "suit": "Major Arcana", "number": 20, "element": "Fire", "astrology": "Pluto",
        "upright": {
            "keywords": ["Reckoning", "Awakening", "Calling", "Absolution", "Rebirth"],
            "general": "The cosmic trumpet sounds a higher calling. You are evaluating past deeds, shedding guilt, and stepping into spiritual awakening.",
            "love": "Forgiving past grievances, clear commitment decisions, and profound relationship renewal.",
            "career": "Answering your true vocation, vindication after tough trials, and decisive life-path decisions.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Self-doubt", "Harsh self-criticism", "Ignoring the call", "Regret", "Stagnation"],
            "general": "Paralyzing self-blame, refusing to heed your calling, or dragging past guilt forward.",
            "love": "Holding grudges, inability to forgive an ex, or repeating old mistakes.",
            "career": "Doubting your qualifications, refusing a career promotion, or lingering in regret.",
            "yes_no": "No"
        },
        "image_url": f"{BASE_IMG_URL}/m20.jpg"
    },
    {
        "id": 21, "name": "The World", "suit": "Major Arcana", "number": 21, "element": "Earth", "astrology": "Saturn",
        "upright": {
            "keywords": ["Completion", "Wholeness", "Accomplishment", "Travel", "Fulfillment"],
            "general": "The final destination of the hero's journey: total completion, holistic integration, triumph, global travel, and ultimate fulfillment.",
            "love": "Reaching an ecstatic relationship milestone, deep spiritual and physical union, or international love.",
            "career": "Successfully concluding a monumental project, global business expansion, and career mastery.",
            "yes_no": "Yes"
        },
        "reversed": {
            "keywords": ["Incompletion", "Lack of closure", "Shortcuts", "Empty victory", "Delays"],
            "general": "Falling just short of the finish line due to unresolved details or lack of emotional closure.",
            "love": "Unresolved closure from an old relationship preventing full openness with a new partner.",
            "career": "Last-minute project roadblocks, delayed graduation/launch, or hollow achievements.",
            "yes_no": "Maybe"
        },
        "image_url": f"{BASE_IMG_URL}/m21.jpg"
    }
]

# Suits definitions for Minor Arcana
SUITS_INFO = {
    "Wands": {"element": "Fire", "realm": "Passion, ambition, creativity, willpower, and physical energy", "prefix": "w"},
    "Cups": {"element": "Water", "realm": "Emotions, intuition, love, relationships, and subconscious", "prefix": "c"},
    "Swords": {"element": "Air", "realm": "Intellect, truth, communication, thoughts, and conflict", "prefix": "s"},
    "Pentacles": {"element": "Earth", "realm": "Finances, material world, health, work, and grounding", "prefix": "p"}
}

MINOR_NAMES = [
    "Ace", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
    "Page", "Knight", "Queen", "King"
]

def generate_minor_arcana():
    cards = []
    card_id = 22
    for suit, info in SUITS_INFO.items():
        elem = info["element"]
        for rank_idx, rank_name in enumerate(MINOR_NAMES, 1):
            full_name = f"{rank_name} of {suit}"
            
            # Contextual keywords and meanings based on rank and suit
            if rank_name == "Ace":
                kw_up = [f"New {suit.lower()} opportunity", "Raw potential", "Inspiration", "Abundance"]
                kw_rev = ["Missed chance", "Stalled start", "Creative block", "Lack of focus"]
                gen_up = f"A powerful new seed of {elem} energy is sprouting. Grasp this fresh opportunity with full enthusiasm."
                gen_rev = f"A promising start faces delays or hesitation. Don't let valuable opportunities slip through your fingers."
                yn = "Yes"
            elif rank_name == "Two":
                kw_up = ["Planning", "Balance", "Decisions", "Partnership"]
                kw_rev = ["Imbalance", "Hesitation", "Conflict", "Disorganization"]
                gen_up = f"Balancing priorities and weighing two paths in {suit.lower()}. Plan your next strategic moves."
                gen_rev = f"Struggling to manage competing demands or paralyzed by indecision in your {elem} sphere."
                yn = "Yes" if suit in ["Cups", "Wands"] else "Maybe"
            elif rank_name == "Three":
                kw_up = ["Growth", "Collaboration", "Celebration", "Expansion"]
                kw_rev = ["Delays", "Third-party friction", "Isolation", "Misalignment"]
                gen_up = f"Initial efforts bear fruit. Expansion, collaborative synergy, and positive momentum in {suit.lower()}."
                gen_rev = f"Obstacles in teamwork or delays in realizing expected results in your endeavors."
                yn = "Yes" if suit != "Swords" else "No"
            elif rank_name == "Four":
                kw_up = ["Stability", "Foundation", "Rest", "Structure"]
                kw_rev = ["Restlessness", "Greed", "Stagnation", "Rigidity"]
                gen_up = f"Building a solid resting foundation. Security, peace, and grounding in {suit.lower()}."
                gen_rev = f"Comfort turning into a gilded cage or breaking out of stale routines."
                yn = "Yes" if suit in ["Wands", "Pentacles"] else "Maybe"
            elif rank_name == "Five":
                kw_up = ["Conflict", "Competition", "Challenge", "Loss"]
                kw_rev = ["Resolution", "Forgiveness", "Moving on", "Overcoming conflict"]
                gen_up = f"Testing trials, competition, or temporary hardships requiring mental fortitude."
                gen_rev = f"The storm is clearing; reconciliation, healing, and lessons learned from past friction."
                yn = "No"
            elif rank_name == "Six":
                kw_up = ["Victory", "Harmony", "Generosity", "Progress"]
                kw_rev = ["Ego", "Unbalanced sharing", "Past nostalgia", "Delay"]
                gen_up = f"Sweet rewards, triumphant breakthroughs, mutual generosity, and peaceful progress in {suit.lower()}."
                gen_rev = f"Past nostalgia trapping you, or strings attached to gifts and accomplishments."
                yn = "Yes"
            elif rank_name == "Seven":
                kw_up = ["Perseverance", "Strategy", "Assessment", "Choices"]
                kw_rev = ["Giving up", "Illusion", "Overwhelmed", "Deception"]
                gen_up = f"Defending your position, evaluating your investment, and remaining strategic amid complexity."
                gen_rev = f"Overwhelmed by confusing choices or conceding ground prematurely."
                yn = "Maybe"
            elif rank_name == "Eight":
                kw_up = ["Speed", "Mastery", "Transition", "Dedication"]
                kw_rev = ["Delays", "Burnout", "Frustration", "Impatience"]
                gen_up = f"Rapid movement, honing fine craftsmanship, and actively walking toward higher horizons."
                gen_rev = f"Frustrating speedbumps, cutting corners, or feeling stuck in a repetitive cycle."
                yn = "Yes" if suit in ["Wands", "Pentacles"] else "Maybe"
            elif rank_name == "Nine":
                kw_up = ["Resilience", "Satisfaction", "Wishes fulfilled", "Culmination"]
                kw_rev = ["Exhaustion", "Overwhelm", "Smugness", "Persistent worry"]
                gen_up = f"Standing strong on the brink of victory; your wishes and endurance are paying off handsomely."
                gen_rev = f"Weariness from ongoing battles or self-inflicted mental anxiety."
                yn = "Yes" if suit != "Swords" else "No"
            elif rank_name == "Ten":
                kw_up = ["Completion", "Legacy", "Culmination", "Abundance"]
                kw_rev = ["Burden", "Overextension", "Collapse", "Family friction"]
                gen_up = f"The ultimate fulfillment, rich legacy, and emotional or material wealth in {suit.lower()}."
                gen_rev = f"Crushed beneath heavy burdens, or reaching a breaking point that demands unloading."
                yn = "Yes" if suit in ["Cups", "Pentacles"] else "No"
            elif rank_name == "Page":
                kw_up = ["Curiosity", "Fresh message", "Enthusiasm", "Learning"]
                kw_rev = ["Childishness", "Bad news", "Immaturity", "Lack of direction"]
                gen_up = f"An eager apprentice carrying fresh messages, youthful optimism, and exciting ideas in {suit.lower()}."
                gen_rev = f"Gossip, immature behavior, or ungrounded daydreams that lead nowhere."
                yn = "Yes"
            elif rank_name == "Knight":
                kw_up = ["Action", "Pursuit", "Courage", "Movement"]
                kw_rev = ["Impulsivity", "Recklessness", "Delay", "Volatile energy"]
                gen_up = f"Charging forward with dynamic fervor. You are pursuing your desires with bold passion in {suit.lower()}."
                gen_rev = f"Rushing heedlessly into conflict, or reckless ambition causing unnecessary friction."
                yn = "Yes"
            elif rank_name == "Queen":
                kw_up = ["Nurturing mastery", "Confidence", "Grace", "Intuitive warmth"]
                kw_rev = ["Insecurity", "Jealousy", "Demanding", "Coldness"]
                gen_up = f"Mature feminine mastery over {elem} energy. Charismatic, grounded, and deeply capable."
                gen_rev = f"Emotional coldness, manipulation, or insecurity undermining your authority."
                yn = "Yes"
            elif rank_name == "King":
                kw_up = ["Leadership", "Authority", "Mastery", "Success"]
                kw_rev = ["Tyranny", "Stubbornness", "Weakness", "Domination"]
                gen_up = f"Supreme executive mastery, visionary leadership, and commanding respect in {suit.lower()}."
                gen_rev = f"Authoritarian micromanagement, ruthlessness, or failing to command authority."
                yn = "Yes"

            cards.append({
                "id": card_id,
                "name": full_name,
                "suit": suit,
                "number": rank_idx,
                "element": elem,
                "astrology": f"{elem} Sign",
                "upright": {
                    "keywords": kw_up,
                    "general": gen_up,
                    "love": f"Upright romantic expression of {full_name}: fostering genuine connection and positive growth.",
                    "career": f"Upright career trajectory for {full_name}: constructive progress, strategic focus, and tangible success.",
                    "yes_no": yn
                },
                "reversed": {
                    "keywords": kw_rev,
                    "general": gen_rev,
                    "love": f"Reversed romantic advice for {full_name}: address underlying communication barriers and emotional blocks.",
                    "career": f"Reversed workplace advisory for {full_name}: pause before acting, double-check details, and avoid unnecessary risks.",
                    "yes_no": "No" if yn == "Yes" else "Maybe"
                },
                "image_url": f"{BASE_IMG_URL}/{info['prefix']}{rank_idx:02d}.jpg"
            })
            card_id += 1

    return cards

# Combine full 78 cards
TAROT_DECK = MAJOR_ARCANA + generate_minor_arcana()
CARD_BY_ID = {c["id"]: c for c in TAROT_DECK}
CARD_BY_NAME = {c["name"].lower(): c for c in TAROT_DECK}
