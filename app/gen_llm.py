import os
import json
import random
import re
import queue
import logging
from threading import Thread
from typing import List, Tuple
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger("gen_llm")
logging.basicConfig(level=logging.INFO)

TIMEOUT_SECONDS = int(os.getenv("LLM_TIMEOUT_SECONDS", "120"))

# Simple local deterministic fallback implementations
STOPWORDS = {"the","and","for","with","that","this","from","using","use","about",
             "understand","explain","describe","compare","apply","discuss","know"}

# verbs/phrases we absolutely want to avoid using in stems/templates
FORBIDDEN_VERBS = {"understand", "apply", "compare", "explain", "describe", "discuss", "demonstrate", "understanding"}

# Topic-specific keywords to drive offline generation. Keys are normalized module names.
MODULE_KEYWORDS = {
    "concurrency & threads": ["race condition", "mutual exclusion", "lock", "semaphore", "deadlock", "monitor", "critical section", "scheduling"],
    "concurrency": ["race condition", "mutual exclusion", "lock", "semaphore", "deadlock", "monitor"],
    "networking basics": ["tcp", "udp", "socket", "three-way handshake", "dns", "ip", "subnetting", "osi layer"],
    "networking": ["tcp", "udp", "socket", "dns", "ip", "subnetting", "osi"],
    "software testing": ["unit test", "integration test", "mock", "test double", "coverage", "edge case"],
}


def get_module_keywords(module_name: str) -> List[str]:
    if not module_name:
        return []
    key = module_name.strip().lower()
    # try exact then substring matching
    if key in MODULE_KEYWORDS:
        return MODULE_KEYWORDS[key]
    for k, v in MODULE_KEYWORDS.items():
        if k in key or key in k:
            return v
    return []

def _tok(text: str) -> List[str]:
    return re.findall(r"[A-Za-z][A-Za-z0-9_+-]*", text or "")


def _extract_key_phrase(text: str) -> str:
    """Extract a multi-word key phrase from text if possible.
    Heuristic: find the longest contiguous run of non-stopword tokens (preserve original casing).
    Prefer runs that contain an uppercase token (e.g., acronyms like TCP) or numeric tokens.
    """
    if not text:
        return ""
    words = re.findall(r"\b[A-Za-z0-9][A-Za-z0-9_+-]*\b", text)
    best = []
    cur = []
    for w in words:
        if w.lower() in STOPWORDS:
            if len(cur) > len(best):
                best = cur
            cur = []
        else:
            cur.append(w)
    if len(cur) > len(best):
        best = cur
    # prefer a phrase that is at least 2 tokens long
    if len(best) >= 2:
        # choose the one containing an uppercase or number if available
        for i in range(len(best)):
            if any(c.isupper() or c.isdigit() for c in best[i]):
                return " ".join(best)
        return " ".join(best)
    # fallback to single non-stopword token
    toks = [w for w in words if w.lower() not in STOPWORDS]
    return toks[0] if toks else "Concept"


def normalize_text(text: str) -> set:
    """Return a set of normalized tokens for simple semantic comparison."""
    toks = [w.lower() for w in _tok(text)]
    toks = [w for w in toks if w and w not in STOPWORDS]
    return set(toks)


def is_similar(a: str, b: str, thresh: float = 0.6) -> bool:
    """Simple Jaccard similarity over token sets to detect near-duplicates."""
    sa = normalize_text(a)
    sb = normalize_text(b)
    if not sa or not sb:
        return False
    inter = sa.intersection(sb)
    union = sa.union(sb)
    score = len(inter) / len(union)
    return score >= thresh


def _shorten_choice(text: str, max_words: int = 6) -> str:
    """Return a concise phrase for an option: truncate to max_words and strip punctuation."""
    if not text:
        return text
    # remove excessive whitespace and newline
    s = ' '.join(text.split())
    # if it's long, truncate to max_words
    parts = s.split()
    if len(parts) > max_words:
        s = ' '.join(parts[:max_words])
        # avoid cutting in middle of punctuation
        if s[-1] not in '.?!,':
            s = s.rstrip(',.')
    # drop trailing punctuation
    return s.strip(' .,:;\n\t')


def _make_noun_phrase(token: str) -> str:
    """Convert a short token or fragment into a concise noun-phrase distractor.
    Examples: 'access' -> 'Access mechanism', 'dns' -> 'DNS service'. Keeps multi-word phrases unchanged.
    """
    if not token:
        return token
    s = token.strip()
    # If it's multi-word already, return title-cased trimmed version
    if len(s.split()) > 1:
        return s.strip()
    # normalize common abbreviations/upper-case tokens
    if s.isupper() or any(c.isdigit() for c in s):
        return s
    # remove trailing punctuation
    s = s.strip(' .,:;')
    # heuristic mappings for common short tokens
    mappings = {
        'access': 'Access mechanism',
        'conflicts': 'Conflict handling',
        'synchronization': 'Synchronization mechanism',
        'handshake': 'Handshake process',
        'doubles': 'Test doubles',
        'test': 'Testing practice',
        'unit': 'Unit testing',
    }
    low = s.lower()
    if low in mappings:
        return mappings[low]
    # otherwise return a generic noun phrase
    if len(s) <= 4:
        return s.capitalize() + ' concept'
    return s.capitalize()

def _keyword(text: str) -> str:
    words = [w.lower() for w in _tok(text)]
    words = [w for w in words if len(w) >= 4 and w not in STOPWORDS]
    return (words[0] if words else (_tok(text)[0] if _tok(text) else "Concept")).capitalize()

def _offline_mcq(lo_text: str, module_texts: List[str] = None, module_name: str = None) -> Tuple[str, List[str], str]:
    """Generate a realistic MCQ locally without API calls.
    Creates a stem based on the learning objective and realistic distractors."""
    
    # Prefer module-level keywords if available (avoid generic verbs like 'understand')
    module_keys = get_module_keywords(module_name)
    if module_keys:
        key = random.choice(module_keys)
    else:
        # Extract key concepts from the learning objective
        words = _tok(lo_text)
        key_words = [w for w in words if w.lower() not in STOPWORDS and len(w) >= 4]
        if not key_words:
            key_words = words[:3] if words else ["Concept"]
        key = key_words[0].capitalize()
    # ensure key_words is defined (used in templates)
    if 'key_words' not in locals():
        key_words = key.split() if isinstance(key, str) else [str(key)]
    
    # Generate realistic stem variations based on the selected key.
    # Avoid embedding raw learning-objective verbs (e.g. 'understand', 'apply') in stems.
    verb_phrases = [
        f"Which of the following best describes {key}?",
        f"What is the primary purpose of {key}?",
        f"Which statement is true regarding {key}?",
        f"What is an example of {key}?",
        f"Which of the following is NOT a characteristic of {key}?",
        f"{key}: which statement is correct?",
    ]
    stem = random.choice(verb_phrases)
    
    # Generate realistic correct answer and distractors
    # Prefer concise, noun-phrase correct answers (avoid gerunds like 'Understanding')
    correct_answers = [
        key,
        f"A mechanism for {key.lower()}",
        f"An example of {key.lower()}",
        f"{key} (core concept)",
    ]
    correct = random.choice(correct_answers)
    
    # Generate realistic distractors that are plausible but incorrect
    distractor_patterns = [
        lambda k, k2: f"Ignoring {k.lower()} requirements",
        lambda k, k2: f"Using {k.lower()} without validation",
        lambda k, k2: f"Overcomplicating {k.lower()}",
        lambda k, k2: f"Assuming {k.lower()} is not needed",
        lambda k, k2: f"Always applying {k.lower()}",
        lambda k, k2: f"Using only {k.lower()} in all cases",
        lambda k, k2: f"Disabling {k.lower()} checks",
    ]
    
    # Try to build distractors from module_texts if provided
    distractors = []
    if module_texts:
        # collect potential tokens from module texts
        mtoks = []
        for t in module_texts:
            mtoks.extend([w for w in _tok(t) if w.lower() not in STOPWORDS and len(w) >= 4])
        mtoks = [w for w in dict.fromkeys(mtoks) if w.lower() != key.lower()]
        if mtoks:
            sample = random.sample(mtoks, min(3, len(mtoks)))
            # convert short tokens into noun-phrases
            distractors.extend([_make_noun_phrase(s) for s in sample])
    # If module keywords available, add related phrases as distractors
    if not distractors and module_keys:
        # take other module keys besides the selected key
        other = [k for k in module_keys if k.lower() != key.lower()]
        if other:
            sample = random.sample(other, min(3, len(other)))
            distractors.extend([_make_noun_phrase(s) for s in sample])

    if len(distractors) < 3:
        k2 = key_words[1] if len(key_words) > 1 else "design"
        distractors.extend([p(key, k2) for p in distractor_patterns[:3 - len(distractors)]])

    # prepare choices: shorten and deduplicate while keeping correct answer present
    raw_choices = [correct] + distractors
    processed = []
    seen = set()
    for c in raw_choices:
        # normalize single-token distractors into noun-phrases first
        cand = _make_noun_phrase(c) if isinstance(c, str) else c
        short = _shorten_choice(cand)
        key = short.lower()
        if not short or key in seen:
            continue
        seen.add(key)
        processed.append(short)
    # ensure we have 4 choices; if not, add pattern distractors
    pattern_pool = [p(key, None) for p in distractor_patterns]
    i = 0
    while len(processed) < 4:
        cand = _shorten_choice(pattern_pool[i % len(pattern_pool)])
        if cand.lower() not in seen:
            processed.append(cand)
            seen.add(cand.lower())
        i += 1
    random.shuffle(processed)
    return stem, processed, _shorten_choice(correct)


def generate_mcq_from_content(content_text: str, lo_text: str = None, module_name: str = None) -> Tuple[str, List[str], str]:
    """Generate a simple MCQ grounded in a provided content passage.
    Strategy:
    - Split content into sentences and pick a sentence containing a strong keyword.
    - Create a cloze-style stem by blanking the keyword in that sentence.
    - Use other nouns/keywords from content as distractors where possible.
    """
    sents = re.split(r'(?<=[.!?])\s+', (content_text or "").strip())
    candidates = []
    for s in sents:
        toks = [w for w in _tok(s) if w.lower() not in STOPWORDS and len(w) >= 4]
        if toks:
            candidates.append((s, toks))
    if not candidates and sents:
        # fallback to any non-empty sentence
        for s in sents:
            if s.strip():
                candidates.append((s, _tok(s)))
    if not candidates:
        # fallback to LO-level generator
        return _offline_mcq(lo_text or "Content", module_name=module_name)

    sent, toks = random.choice(candidates)
    module_keys = get_module_keywords(module_name)

    def _contains_forbidden(text: str) -> bool:
        if not text:
            return False
        low = text.lower()
        return any(re.search(r"\b" + re.escape(v) + r"\b", low) for v in FORBIDDEN_VERBS)

    # If module keywords are available, prefer them for both stem and distractors.
    if module_keys:
        chosen = None
        for k in module_keys:
            if k.lower() in sent.lower():
                chosen = k
                break
        key = chosen if chosen else random.choice(module_keys)
        # If the chosen key appears in the sentence, blank it; otherwise use a module-driven template.
        if key.lower() in sent.lower() and not _contains_forbidden(sent):
            stem = re.sub(re.escape(key), '_____', sent, flags=re.IGNORECASE)
            stem = stem.strip()
            if not stem.endswith('?'):
                if not stem.endswith('.'): stem += '.'
                stem = f"Fill the blank: {stem}"
        else:
            stem = random.choice([
                f"Which of the following best describes {key}?",
                f"What is the primary purpose of {key}?",
                f"What is an example of {key}?",
            ])
    else:
        # No module-keywords: try to extract a key phrase but avoid forbidden LO verbs.
        key_phrase = _extract_key_phrase(sent)
        if _contains_forbidden(key_phrase) or _contains_forbidden(sent):
            # fallback: pick a clean token from toks
            key = random.choice([t for t in toks if t.lower() not in STOPWORDS]) if toks else "Concept"
            stem = random.choice([
                f"Which of the following best describes {key}?",
                f"What is the primary purpose of {key}?",
                f"What is an example of {key}?",
            ])
        else:
            key = key_phrase
            if key.lower() in sent.lower():
                stem = re.sub(re.escape(key), '_____', sent, flags=re.IGNORECASE)
                stem = stem.strip()
                if not stem.endswith('?'):
                    if not stem.endswith('.'): stem += '.'
                    stem = f"Fill the blank: {stem}"
            else:
                stem = random.choice([
                    f"Which of the following best describes {key}?",
                    f"What is the primary purpose of {key}?",
                    f"What is an example of {key}?",
                ])

    # Gather candidate distractor words from content tokens
    all_tokens = [w for w in _tok(content_text) if w.lower() not in STOPWORDS and len(w) >= 4]
    other_tokens = [t for t in dict.fromkeys(all_tokens) if t.lower() != key.lower()]
    # At this point `key` is set. Gather distractor candidates from content tokens.
    distractors = []
    # try to pick up to 3 distinct token-based distractors (sample if available)
    if other_tokens:
        sample = random.sample(other_tokens, min(3, len(other_tokens)))
        # convert short tokens into noun-phrases before adding
        distractors.extend([_make_noun_phrase(s) for s in sample])

    # If not enough, use pattern-based distractors
    if len(distractors) < 3:
        patterns = [
            lambda k: f"Incorrect handling of {k}",
            lambda k: f"Unrelated {k} concept",
            lambda k: f"Common misconception about {k}",
        ]
        i = 0
        while len(distractors) < 3:
            distractors.append(patterns[i % len(patterns)](key))
            i += 1

    raw_choices = [key] + distractors[:3]
    processed = []
    seen = set()
    for c in raw_choices:
        short = _shorten_choice(c)
        key_norm = short.lower()
        if not short or key_norm in seen:
            continue
        seen.add(key_norm)
        processed.append(short)
    # fill to 4
    patterns = [
        lambda k: f"Incorrect handling of {k}",
        lambda k: f"Common misconception about {k}",
        lambda k: f"Not related to {k}",
    ]
    i = 0
    while len(processed) < 4:
        cand = _shorten_choice(patterns[i % len(patterns)](key))
        if cand.lower() not in seen:
            processed.append(cand)
            seen.add(cand.lower())
        i += 1
    random.shuffle(processed)
    return stem, processed, _shorten_choice(key)

# LLM wrappers: try Gemini/OpenAI with a hard timeout; if not available or errors, fallback

def _call_gemini(prompt: str) -> str:
    try:
        import google.generativeai as genai
    except Exception as e:
        raise RuntimeError("google-generativeai not available") from e
    
    # Allow users to provide a Jetstream key via `JETSTREAM_API_KEY` or fall back to `GEMINI_API_KEY`.
    api_key = os.getenv("JETSTREAM_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("Gemini/Jetstream API key not set (set JETSTREAM_API_KEY or GEMINI_API_KEY)")
    
    # Support custom base URL for Jetstream or other Gemini-compatible endpoints
    base_url = os.getenv("JETSTREAM_BASE_URL")
    if base_url:
        logger.info(f"Using custom Jetstream endpoint: {base_url}")
        import google.ai.generativelanguage as glm
        # Configure with custom transport for Jetstream endpoint
        genai.configure(api_key=api_key, transport='rest', client_options={'api_endpoint': base_url})
    else:
        genai.configure(api_key=api_key)
    models = [os.getenv("GEMINI_MODEL", "gemini-1.5-flash-latest")]

    result_q = queue.Queue()
    last_err = None

    def _try():
        nonlocal last_err
        for m in models:
            try:
                model = genai.GenerativeModel(m)
                resp = model.generate_content(prompt, request_options={"timeout": TIMEOUT_SECONDS})
                text = getattr(resp, "text", "") or ""
                if text.strip():
                    result_q.put((True, text))
                    return
            except Exception as e:
                last_err = e
                continue
        result_q.put((False, last_err))

    t = Thread(target=_try, daemon=True)
    t.start()
    t.join(timeout=TIMEOUT_SECONDS + 2)

    try:
        ok, val = result_q.get_nowait()
        if ok:
            return val
        else:
            raise val or RuntimeError("Gemini failed")
    except queue.Empty:
        raise TimeoutError("Gemini call timed out")


def _call_openai(prompt: str) -> str:
    try:
        from openai import OpenAI
    except Exception as e:
        raise RuntimeError("openai package not available") from e
    
    # Support Jetstream or custom OpenAI-compatible endpoints
    api_key = os.getenv("JETSTREAM_API_KEY") or os.getenv("OPENAI_API_KEY")
    base_url = os.getenv("JETSTREAM_BASE_URL") or os.getenv("OPENAI_API_BASE")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    
    if not api_key:
        raise RuntimeError("API key not set (set JETSTREAM_API_KEY or OPENAI_API_KEY)")
    
    # Create client with custom base URL if provided
    client_kwargs = {"api_key": api_key}
    if base_url:
        client_kwargs["base_url"] = base_url
        logger.info(f"Using custom OpenAI-compatible endpoint: {base_url}")
    
    client = OpenAI(**client_kwargs)
    
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            timeout=TIMEOUT_SECONDS
        )
        return resp.choices[0].message.content
    except Exception as e:
        logger.exception(f"OpenAI/Jetstream call failed: {e}")
        raise


def _llm_call(prompt: str) -> str:
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    # Support explicit 'jetstream' alias which maps to the Gemini/Jetstream wrapper.
    if provider in ("gemini", "jetstream"):
        return _call_gemini(prompt)
    elif provider == "openai":
        return _call_openai(prompt)
    else:
        raise RuntimeError("Unknown LLM_PROVIDER: set LLM_PROVIDER to 'jetstream', 'gemini' or 'openai'")


def _extract_json_from_llm_response(text: str) -> dict:
    """Extract JSON from LLM response that may contain reasoning tokens like <think>...</think>."""
    # Remove <think> tags and content
    cleaned = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
    cleaned = re.sub(r'</?think>', '', cleaned)
    
    # Try direct parse first
    try:
        return json.loads(cleaned.strip())
    except Exception:
        pass
    
    # Find JSON object in text
    start = cleaned.find('{')
    end = cleaned.rfind('}')
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(cleaned[start:end+1])
        except Exception:
            pass
    
    # Try to find json in code blocks
    json_match = re.search(r'```(?:json)?\s*({.*?})\s*```', cleaned, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except Exception:
            pass
    
    return None


def generate_mcq_from_lo(lo_text: str, module_texts: List[str] = None, module_name: str = None) -> Tuple[str, List[str], str]:
    """Try LLM and fall back to deterministic offline function."""
    # If the app is explicitly configured for offline/deterministic mode,
    # skip any network LLM calls and return the deterministic fallback.
    if os.getenv("LLM_PROVIDER", "gemini").lower() == "offline":
        # Pass module_texts/module_name to offline generator so it can build better distractors
        return _offline_mcq(lo_text, module_texts=module_texts, module_name=module_name)
    
    # Improved prompt for DeepSeek-R1 and other reasoning models
    module_context = f"\nModule: {module_name}" if module_name else ""
    prompt = f"""Create a multiple choice question for computer science students.{module_context}

Learning Objective: {lo_text}

Requirements:
- Write a clear, specific question stem about {module_name or 'this topic'}
- Provide exactly 4 answer choices
- Make choices realistic and plausible
- Only one choice should be correct

Return ONLY valid JSON in this exact format:
{json.dumps({'stem': 'Your question here?', 'choices': ['Choice A', 'Choice B', 'Choice C', 'Choice D'], 'correct_index': 0}, indent=2)}

Do not include explanations outside the JSON. The correct_index is 0-3 indicating which choice is correct."""
    
    try:
        txt = _llm_call(prompt)
        logger.info(f"LLM response length: {len(txt)} chars")
        
        data = _extract_json_from_llm_response(txt)
        
        if data:
            stem = (data.get("stem") or "").strip()
            choices = data.get("choices") or []
            ci = int(data.get("correct_index", 0)) if data.get("correct_index") is not None else 0
            
            if stem and choices and len(choices) >= 4:
                correct = choices[ci] if 0 <= ci < len(choices) else choices[0]
                logger.info(f"Successfully parsed LLM MCQ: {stem[:50]}...")
                return stem, choices[:4], correct
            else:
                logger.warning(f"LLM returned incomplete data: stem={bool(stem)}, choices={len(choices)}")
        else:
            logger.warning(f"Failed to parse JSON from LLM response")
    except Exception as e:
        logger.exception(f"LLM failed: {e}")
    
    # fallback
    logger.info("Falling back to offline generator")
    return _offline_mcq(lo_text, module_texts=module_texts, module_name=module_name)


def llm_mcq_for_objectives(objectives: List[str], count: int = 5) -> List[dict]:
    out = []
    seen = set()
    i = 0
    attempts = max(count * 3, 10)
    while len(out) < count and i < attempts and objectives:
        lo = objectives[i % len(objectives)]
        stem, choices, answer = generate_mcq_from_lo(lo)
        k = stem.lower().strip()
        if k and k not in seen:
            seen.add(k)
            out.append({"stem": stem, "choices": choices, "answer": answer})
        i += 1
    # top up with deterministic if still short
    j = 0
    while len(out) < count and objectives:
        lo = objectives[j % len(objectives)]
        stem, choices, answer = _offline_mcq(lo)
        k = stem.lower().strip()
        if k not in seen:
            seen.add(k)
            out.append({"stem": stem, "choices": choices, "answer": answer})
        j += 1
    return out
