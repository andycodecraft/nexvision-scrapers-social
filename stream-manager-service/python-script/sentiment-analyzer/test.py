# https://github.com/YarikMR/Multi-Language_Sentiment_Classifier/blob/master/MSE_post.ipynb

import os
import pickle

import numpy as np
import pandas as pd
import tensorflow as tf
import tensorflow_hub as hub
import tensorflow_text
from keras.callbacks import EarlyStopping, ReduceLROnPlateau
from keras.layers import Dense, Dropout
from keras.models import Sequential

# Load the pretrain model https://tfhub.dev/google/universal-sentence-encoder-multilingual-qa/3
module = hub.load('universal-sentence-encoder-multilingual-qa_3')

DATASET_PATH = 'data/train.csv'
EMBEDDING_PATH = 'model/embedding_vectors.m'
MODEL_PATH = 'model/sentiment_classifier.m'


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


def sentiment(s_setence: str)-> str:    
    nn_model = get_model()
    s_vector = sentences_vectors([s_setence])
    s_prediction = np.argmax(nn_model.predict(s_vector.numpy()), axis=1)
    s_prob = nn_model.predict(s_vector.numpy())
    decode = {0: 'positive', 1: 'negative'} 
    sentiment= decode[s_prediction[0]] if s_prob.max() >= 0.7 else 'neutral'
    return sentiment



print(1, sentiment("I love my phone"), "pos")
print(2, sentiment("J'aime le traitement du langage naturel"), "pos")
print(3, sentiment("Just bought redeeming love by francine rivers. You should do the same.  reading time."), "pos")
print(4, sentiment("This guy trains birds...but PAY ATTN: squeeze page look familiar, anyone?  haha...  www.birdtricks.com/ParrotAttacksBaby"), "pos")
print(5, sentiment("ي أقدار وستجري كما كتبت ف يارب هب لنا من الأقدار أجملها �"), "pos")
print(6, sentiment("هذة الحياة.. حين تنوي ان تطعم اثنين حلاوتها ❤ ومرارتها.. 💔 في وقت واحد 👌 تنصب لهما فخ الحب"), "pos")
print(7, sentiment("weiter! weiter! weiter! WEITER!!! #BVB"), "pos")
print(8, sentiment("Kommt zwar ein Tag zu spät an ist dennoch sehr cool! @BVB https://t.co/Q7EdBV5gXt"), "pos")
print(9, sentiment("@Cristiano Grande vittoria!?? https://t.co/IVQKRC3cR6"), "pos")
print(10, sentiment("@SkySport @PSG_inside @neymarjr Neymar e Mbappé restano al PSG. Bene bene bene. Restate restate"), "pos")
print(11, sentiment("@chiellini @juventusfc Capitano sei il migliore al mondo nel tuo ruolo e non solo... ? ti adoro ?????"), "pos")


print(1, sentiment("El coronavirus es una nueva enfermedad"), "neg")
print(2, sentiment("I hate when I have to call and wake people up"), "neg")
print(3, sentiment("our duck and chicken are taking wayyy too long to hatch "), "neg")
print(4, sentiment("I'm so cold"), "neg")
print(5, sentiment("ممكن تعلمني وانت لاعب خبره وفريقك ناقص لاعب والبريك عنده كرت اصفر .، ليه ما سقطت بعد…"), "neg")
print(6, sentiment("أجانب يقومون الصباح .. ويسوون رياضة 🏃🏼‍♂ ويرجعون ياخذون دش ويفطرون ويشربون شاهي ☕ ويقرؤن الجريدة وبعدها يروح…"), "neg")
print(7, sentiment("@december1515 @ManUtd Absolute ambush ?????"), "neg")
print(8, sentiment("Eine Mannschaft die 15 Punkte liegen lässt kann nicht mit nichts dir nichts in die Winterpause gewunken werden #hahohe @HerthaBSC"), "neg")
print(9, sentiment("@TheMoralyzer @nicos_moriello @StanisLaRochele @Vivo_e_vegeto @DiegoMontuori @sscnapoli @douglascosta È inutile che cerchiate di far credere che non contiamo un cazzo, perché vi mettete a cantare i cori del Napoli “rivisitati” allo Stadium a cazzo di cane... ? Poi se vuoi negarlo fai ?"), "neg")
print(10, sentiment("@RobMaida @OfficialASRoma @CorSport @LorePelle7 Purtroppo la fragilità dei muscoli è sempre stato il problema di questo ragazzo , anche a #Sassuolo ha avuto molti ( troppi ) infortuni muscolari. Peccato"), "neg")
print(11, sentiment("#AtalantaJuve 2-2... non ci battete giocando 40 minuti in 11 contro 10...non ci battete con arbitraggio a senso unico..gol annullati...non ci battete con @Cristiano 60 minuti in panchina...non ci battete nemmeno se giochiamo bendati.. ?????????#FinoAllaFine #Ronaldo https://t.co/4jrspllqBF"), "neg")
