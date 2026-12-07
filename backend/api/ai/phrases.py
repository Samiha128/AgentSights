"""
عبارات تكشف دور المتحدث (إنجليزية). مؤقتًا في الكود؛ المشروع المرجعي نقلها إلى قاعدة البيانات
(phrase_config) ليعدّلها المسؤول دون نشر جديد. سنفعل مثله عندما نصل لمرحلة الإعدادات.
"""
AGENT_PHRASES = [
    "thank you for calling", "thanks for calling", "thank you for contacting", "how may i help", "how can i help",
    "how may i assist", "how can i assist", "my name is", "is there anything else", "i apologize", "i am sorry to hear",
    "let me look", "let me check", "i can offer", "i will transfer", "your account", "have a great day", "have a lovely day",
    "you are very welcome", "my pleasure",
]
CUSTOMER_PHRASES = [
    "i want to cancel", "i would like to cancel", "cancel my", "i was charged", "my internet", "i am calling about",
    "i would like to know", "i need help", "this is ridiculous", "i am done with", "thanks for nothing",
]

# ── التحليل السلوكي (القوائم نفسها المستعملة في المشروع المرجعي) ──
QUESTION_WORDS = [
    "what", "when", "where", "why", "how", "who", "which",
    "can", "could", "would", "should", "do", "does", "did", "is", "are",
]
LISTENING_PHRASES = [
    "i understand", "i see", "i hear you", "that makes sense", "i appreciate", "thank you for",
    "let me make sure", "if i understand correctly", "so what you're saying", "got it", "okay", "alright",
    "right", "absolutely", "definitely", "certainly", "of course", "sure",
]
