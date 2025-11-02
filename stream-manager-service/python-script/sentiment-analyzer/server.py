# https://github.com/YarikMR/Multi-Language_Sentiment_Classifier/blob/master/MSE_post.ipynb

import os
import pickle
import time
from functools import lru_cache

import numpy as np
import pandas as pd
import tensorflow as tf
import tensorflow_hub as hub
import tensorflow_text
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from keras.callbacks import EarlyStopping, ReduceLROnPlateau
from keras.layers import Dense, Dropout
from keras.models import Sequential

# Load the pretrain model https://tfhub.dev/google/universal-sentence-encoder-multilingual-qa/3
module = hub.load('universal-sentence-encoder-multilingual-qa_3')

DATASET_PATH = 'data/train.csv'
EMBEDDING_PATH = 'model/embedding_vectors.m'
MODEL_PATH = 'model/sentiment_classifier.m'


app = FastAPI()


def sentences_vectors(sentences, batch: int = 1024):
    """
    Compute the sentence embedding in batches to make it memory
    efficient.
    :param sentences: iterable of strings
    :param batch: batches size to compute the embeddings.The smaller
    the longer it takes.
    :return:  numpy nmatrix  of shape (X,512)
    """

    lower = 0
    upper = batch
    sent_vectors = module.signatures['question_encoder'](
        tf.constant(sentences[lower:upper]))["outputs"]
    while upper < len(sentences):
        lower += batch
        upper += batch
        print('Computing the sentence embedding:', lower)
        if sentences:
            sent_vectors = np.concatenate(
                (sent_vectors, module.signatures['question_encoder'](
        tf.constant(sentences[lower:upper]))["outputs"]))
    return sent_vectors
    

def train_model():
    
    # Load dataset
    sentiment_dataset = pd.read_csv(DATASET_PATH, sep='\t', encoding='utf-8')
    print(sentiment_dataset.head())

    # Compute embeddings
    sentences_embeddings = sentences_vectors(sentiment_dataset['text'].to_list())
    
    # Save embedding
    with open(EMBEDDING_PATH, 'wb') as file:
        pickle.dump(sentences_embeddings, file)
    
    # with open(EMBEDDING_PATH, 'rb') as file:
    #     sentences_embeddings = pickle.load(file) 

    # Convert sentiment class one hot enconding
    def sentiment_encode (sentiments:list)-> np.array:
        sentiment_dict = {'POSITIVE': 0, 'NEGATIVE': 1} # 0->negative, 4->positive
        one_hot = np.zeros([len(sentiments),len(sentiment_dict)],dtype=int)
        for index,emotion in enumerate(sentiments):
            one_hot[index][sentiment_dict[emotion]] = 1
        return one_hot
    
    # Encode Target
    target_sentiment = sentiment_encode(sentiment_dataset['target'].to_list())

    # Split dataset
    from sklearn.model_selection import train_test_split
    X_train, X_test, y_train, y_test = train_test_split(sentences_embeddings,
                                                        target_sentiment,
                                                        test_size=0.30)

    # Build model
    input_dim= len(X_train[0])
    output_dim = len(y_train[0])
   
    nn_model = Sequential()
    nn_model.add(Dense(256,input_dim = input_dim, activation = 'relu'))
    nn_model.add(Dropout(.3))
    nn_model.add(Dense(128, activation = 'relu'))
    nn_model.add(Dense(output_dim, activation='softmax'))
    
    nn_model.summary()
    
    # Compile and fit model
    nn_model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
    callbacks = [ ReduceLROnPlateau(monitor='val_loss', patience=5, cooldown=0),
                EarlyStopping(monitor='val_accuracy', min_delta=1e-4, patience=5)]
    nn_model.fit(X_train,
                y_train,
                batch_size=1024,
                epochs=100,
                validation_data=(X_test, y_test),
                validation_split=0.05,
                callbacks=callbacks)
    
    # Save neural network classifier
    with open(MODEL_PATH, 'wb') as file:
        pickle.dump(nn_model,file)
    
    # Evaluate model
    score = nn_model.evaluate(X_test, y_test, batch_size=1024)
    print("ACCURACY:", score[1])
    print("LOSS:", score[0])
    
    return nn_model


model = None
def get_model():
    global model
    if model is None:
        if not os.path.exists(MODEL_PATH):  # train model if not trained yet
            train_model()
        with open(MODEL_PATH, 'rb') as file:
            model = pickle.load(file)
    return model


@lru_cache(maxsize=1024)
def sentiment(s_setence: str)-> str:    
    nn_model = get_model()
    s_vector = sentences_vectors([s_setence])
    s_prediction = np.argmax(nn_model.predict(s_vector.numpy()), axis=1)
    s_prob = nn_model.predict(s_vector.numpy())
    decode = {0: 'positive', 1: 'negative'} 
    sentiment = decode[s_prediction[0]] if s_prob.max() >= 0.7 else 'neutral'
    return sentiment


@app.get("/")
async def root(q):
    result = sentiment(q)
    if result == 'positive':
        return HTMLResponse("True")
    elif result == 'negative':
        return HTMLResponse("False")
    else:
        return HTMLResponse("Unknown")
