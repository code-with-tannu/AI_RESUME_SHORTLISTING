# train_save_vectorizer.py
import os
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer

# ===== Folder containing resume text files =====
RESUME_FOLDER = 'resumes_txt'   # aap ye folder bana ke Resume1.txt, Resume2.txt, Resume3.txt daal do
MODEL_FOLDER = 'models'         # ye folder hona chahiye

# Create model folder if not exists
if not os.path.exists(MODEL_FOLDER):
    os.makedirs(MODEL_FOLDER)

# Read all resumes
resume_texts = []
for filename in os.listdir(RESUME_FOLDER):
    if filename.endswith('.txt'):
        with open(os.path.join(RESUME_FOLDER, filename), 'r', encoding='utf-8') as f:
            text = f.read()
            resume_texts.append(text)

# Train TF-IDF vectorizer
vectorizer = TfidfVectorizer(stop_words='english')
vectorizer.fit(resume_texts)

# Save vectorizer
vectorizer_path = os.path.join(MODEL_FOLDER, 'vectorizer.pkl')
with open(vectorizer_path, 'wb') as f:
    pickle.dump(vectorizer, f)

print(f"✅ Vectorizer trained and saved at {vectorizer_path}")
