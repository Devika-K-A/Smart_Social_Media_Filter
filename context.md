### Context File for Social Media App with Transformer Backend

#### Overview

This project is a social media app with a real-time comment moderation system. The backend is powered by **Python** and uses a **Transformer-based model** for vulgarity detection, providing a nuanced understanding of text. The frontend, built in React, will interact with this backend. All user data and posts will be stored in a **SQLite** database, and images will be saved to a local `uploads/` folder.

-----

### Core Components

#### 1\. Vulgarity Detection Model (Python)

Instead of a simple library, you'll use the **Hugging Face `transformers` library** and a pre-trained model. A great option for this task is a model fine-tuned for offensive or hate speech detection, such as **DistilBERT** or a similar lightweight model. These models are already trained on a massive amount of text, making them excellent at understanding linguistic patterns. You can use an existing, publicly available, fine-tuned model from the Hugging Face Hub.

**Choosing the right model**:

  * **Lightweight**: Look for models with a smaller number of parameters like `distilbert-base-uncased` to keep the app fast and resource-friendly.
  * **Fine-tuned for Classification**: Find a model already fine-tuned for offensive, toxic, or profane text classification. For example, some models are trained on datasets from the Jigsaw Toxic Comment Classification Challenge. You can also fine-tune a pre-trained model on your own dataset to further improve accuracy for your specific use case.

The model will output a probability score (e.g., between 0 and 1) for a comment being vulgar, which you will then scale to your desired 1-10 rating.

#### 2\. Backend API (Python)

The backend will be built with a framework like **Flask** or **FastAPI**, with the core functionality residing in the `/comment` endpoint.

  * `/comment` (POST):
      * It will receive a user's comment text.
      * The comment is passed to the loaded Transformer model.
      * The model returns a probability score of the comment being vulgar.
      * This score is scaled to a 1-10 rating.
      * Based on the rating, the API follows the business logic:
          * **8-10**: Disallow comment, return an error message.
          * **5-7**: Allow comment, but return a warning message to the frontend for a "soft" flag.
          * **1-4**: Allow comment and save to the database.

#### 3\. Database (SQLite) and Image Uploads

These components remain the same as the previous plan:

  * **SQLite**: Use the built-in `sqlite3` library for a lightweight, serverless database. You'll need tables for `posts` and `comments`.
  * **Image Uploads**: Store images in a designated `uploads/` folder and save the file path in the database.

-----

### Implementation Details

**Required Python Libraries**:

  * **Flask** or **FastAPI**: For the web server.
  * **`transformers`**: This is the key library for loading and using your model.
  * **`torch`** or **`tensorflow`**: The backend for the `transformers` library. PyTorch is a popular choice.
  * **`sqlite3`**: For database operations.
  * **`Pillow`**: For handling image uploads.
  * **`scikit-learn`** and **`numpy`**: For data manipulation and the scoring logic.

**Model Logic**:
The new logic for your vulgarity check would look something like this:

```python
from transformers import pipeline

# Load a pre-trained and fine-tuned model from the Hugging Face Hub
# You would need to choose a specific model like 'unitaryai/detoxify' or 'tarekziade/pardonmyai'
classifier = pipeline("text-classification", model="unitaryai/detoxify")

def get_vulgarity_score_transformer(text):
    # The model returns a dictionary with 'label' and 'score' (probability)
    result = classifier(text)[0]
    # Assuming 'toxic' is the label for vulgarity, we get its score
    score = result['score']
    # Scale the probability to a 1-10 rating
    rating = round(score * 10)
    return rating

def check_comment(comment_text):
    score = get_vulgarity_score_transformer(comment_text)

    if score >= 8:
        return {"status": "disallowed", "message": "Comment is too vulgar. Please try a different one."}
    elif score >= 5:
        return {"status": "warning", "message": "This comment may be inappropriate. Please consider revising it."}
    else:
        return {"status": "allowed", "message": "Comment posted successfully."}
```
