import os
import re
import sys
from functools import lru_cache

import joblib
import pandas as pd
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from langdetect import detect
from sklearn.feature_extraction.text import (CountVectorizer, TfidfTransformer,
                                             TfidfVectorizer)
from sklearn.linear_model import SGDClassifier
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.utils import resample

app = FastAPI()


SUPPORTED_LANG = [
    'en', 
    'id',  # dateset: https://github.com/ialfina/id-hatespeech-detection
    'ar',  # dataset: https://www.kaggle.com/datasets/haithemhermessi/arabic-levantine-hate-speech-detection?select=train.csv
]
CUR_DIR_PATH = os.path.dirname(os.path.realpath(__file__))

def cleaning_text(df, text_field):
    df[text_field] = df[text_field].str.lower()
    df[text_field] = df[text_field].apply(lambda elem: re.sub(r"(@[A-Za-z0-9]+)|(\w+:\/\/\S+)|^rt|http.+?", "", elem))
    return df


def get_model_path(lang_code):
    lang_path = os.path.join(CUR_DIR_PATH, lang_code)
    return os.path.join(lang_path, "model/model.pkl")


def recreate_model(lang_code):
    lang_path = os.path.join(CUR_DIR_PATH, lang_code)
    train = pd.read_csv(os.path.join(lang_path, 'data/train.csv'), sep='\t')
    
    train_clean = cleaning_text(train, "tweet")

    train_major = train_clean[train_clean.label==0]
    train_minor = train_clean[train_clean.label==1]
    train_minor_upsampled = resample(train_minor,replace=True,n_samples=len(train_major),random_state=123)
    train_upsampled = pd.concat([train_minor_upsampled, train_major])
    train_upsampled['label'].value_counts()
    pipeline_SGD = Pipeline([('vect', CountVectorizer()),('tfidf',  TfidfTransformer()),('nb', SGDClassifier()),])

    X_train, X_test, y_train, y_test = train_test_split(train_upsampled['tweet'],train_upsampled['label'],random_state = 0)

    model = pipeline_SGD.fit(X_train, y_train)
    
    joblib.dump(model, get_model_path(lang_code))
    
    # y_predict = model.predict(X_test)
    # from sklearn.metrics import f1_score
    # print("F1 score: ", f1_score(y_test, y_predict))

LANG_MODELS = {}
def get_lang_model(lang_code):
    global LANG_MODELS
    if lang_code not in LANG_MODELS:
        if not os.path.exists(get_model_path(lang_code)):
            recreate_model(lang_code)
        LANG_MODELS[lang_code] = joblib.load(get_model_path(lang_code))
    return LANG_MODELS[lang_code]


@lru_cache(maxsize=1024)
def detect_hate_speech(tweet_text):
    
    lang_code = detect(tweet_text)
    
    if lang_code not in SUPPORTED_LANG:
        return "False"

    model = get_lang_model(lang_code)

    labels = model.predict([tweet_text])
    
    if labels[0] == 1:
        return "True"
    else:
        return "False"


@app.get("/")
async def root(q):
    return HTMLResponse(detect_hate_speech(q))
