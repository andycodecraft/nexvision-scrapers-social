import os
import pickle
import re

import pandas as pd
from langdetect import detect
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score

LABELS = ['obscene','insult','toxic','severe_toxic','identity_hate','threat']
THRESHOLD = 0.6

def clean_text(text):
    text = text.lower()
    text = re.sub(r"what's", "what is ", text)
    text = re.sub(r"\'s", " ", text)
    text = re.sub(r"\'ve", " have ", text)
    text = re.sub(r"can't", "cannot ", text)
    text = re.sub(r"n't", " not ", text)
    text = re.sub(r"i'm", "i am ", text)
    text = re.sub(r"\'re", " are ", text)
    text = re.sub(r"\'d", " would ", text)
    text = re.sub(r"\'ll", " will ", text)
    text = re.sub(r"\'scuse", " excuse ", text)
    text = re.sub('\W', ' ', text)
    text = re.sub('\s+', ' ', text)
    text = text.strip(' ')
    return text


def add_feature(X, feature_to_add):
    '''
    Returns sparse feature matrix with added feature.
    feature_to_add can also be a list of features.
    '''
    from scipy.sparse import csr_matrix, hstack
    return hstack([X, csr_matrix(feature_to_add).T], 'csr')


def train_model():
    
    # load dataset
    train_df = pd.read_csv('./data/train.csv')

    # clean input
    train_df['comment_text'] = train_df['comment_text'].map(lambda com : clean_text(com))
    
    # vectorize the data
    vect = TfidfVectorizer(max_features=5000, stop_words='english')
    X_dtm = vect.fit_transform(train_df.comment_text)
    
    # dump vectorizer
    with open(f"model/vect.dump", 'wb') as fp:
        pickle.dump(vect, fp)
    
    # initialize logical regression model
    logreg = LogisticRegression(C=12.0, max_iter=1000)
        
    # train binary relevance model
    for label in LABELS:
        print('... Processing BR model {}'.format(label))
        y = train_df[label]
        # train the model using X_dtm & y
        logreg.fit(X_dtm, y)
        # compute the training accuracy
        y_pred_X = logreg.predict(X_dtm)
        print('Training accuracy is {}'.format(accuracy_score(y, y_pred_X)))
        # dump model
        with open(f"model/br_{label}.dump", 'wb') as fp:
            pickle.dump(logreg, fp)
    
    # train classifier chain model
    for label in LABELS:
        print('... Processing CC model {}'.format(label))
        y = train_df[label]
        # train the model using X_dtm & y
        logreg.fit(X_dtm, y)
        # compute the training accuracy
        y_pred_X = logreg.predict(X_dtm)
        print('Training Accuracy is {}'.format(accuracy_score(y,y_pred_X)))
        # chain current label to X_dtm
        X_dtm = add_feature(X_dtm, y)
        print('Shape of X_dtm is now {}'.format(X_dtm.shape))
        # dump model
        with open(f"model/cc_{label}.dump", 'wb') as fp:
            pickle.dump(logreg, fp)


MODELS = {}
def get_model(model='br', label='toxic'):
    global MODELS
    model_path = f"model/{model}_{label}.dump"
    if not os.path.exists(model_path):  # if not trained yet
        train_model()
    if model_path not in MODELS:  # if not loaded yet
        with open(model_path, 'rb') as fp:
            MODELS[model_path] = pickle.load(fp)
    return MODELS[model_path]


VECTORIZER = None
def get_vectorizer():
    global VECTORIZER
    vect_path = f"model/vect.dump"
    if not os.path.exists(vect_path):  # if not trained yet
        train_model()
    if not VECTORIZER:  # if not loaded yet
        with open(vect_path, 'rb') as fp:
            VECTORIZER = pickle.load(fp)
    return VECTORIZER


def evaluate_speech(post_text):
    
    # load vectorizer
    vect = get_vectorizer()

    # clean and vectorize input
    cleaned_text = clean_text(post_text)
    x_dtm = vect.transform([cleaned_text])
    
    # evaluate with binary regression model
    result_br = {}
    for label in LABELS:
        logreg = get_model('br', label)
        y_prob = logreg.predict_proba(x_dtm)
        result_br[label] = y_prob[:,1][0]
    
    # evaluate with classifer chain model
    result_cc = {}
    for label in LABELS:
        logreg = get_model('cc', label)
        y_prob = logreg.predict_proba(x_dtm)
        result_cc[label] = y_prob[:,1][0]
        y = logreg.predict(x_dtm)
        x_dtm = add_feature(x_dtm, y)
    
    # calculate and return combined probability
    result = {label: (result_br[label] + result_cc[label]) * 0.5 for label in LABELS}
    return result


def detect_toxic_speech(post_text):
    
    lang_code = detect(post_text)
    if lang_code not in ['en']:
        return "False"

    result = evaluate_speech(post_text)
    
    if result['toxic'] > THRESHOLD:
        return "True"
    else:
        return "False"


print(detect_toxic_speech("""RT @tedlieu: .@elonmusk is not stupid, but this faux “Twitter files” stuff is stupid.

In 2020, the whole world knew what Trump was tweetin…"""))
print(detect_toxic_speech("""RT @bennyjohnson: UPDATE on Twitter Files Bombshell:

Hard Evidence of Twitter rigging the 2020 election was released for the world to see.…"""))
