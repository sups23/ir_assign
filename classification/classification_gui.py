import streamlit as st
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import classification_report, accuracy_score, confusion_matrix
import pickle
import os
import matplotlib.pyplot as plt
import seaborn as sns
import glob
import json
import time

# Set the page title
st.set_page_config(page_title="Coventry Publications Classification System", layout="wide")

# Add a title to the app
st.title("Coventry Publications Classification System")

# Define paths for models and data
MODELS_DIR = "./classification/models"
DATA_DIR = "./classification/data"
PROCESSED_DIR = "./classification/processed"

# Ensure the directories exist
os.makedirs(MODELS_DIR, exist_ok=True)

# Function to list available models
def get_available_models():
    # First, list all files in the models directory to help diagnose issues
    all_pkl_files = glob.glob(os.path.join(MODELS_DIR, "*.pkl"))
    st.sidebar.write(f"Debug: Found {len(all_pkl_files)} PKL files in models directory")
    
    if not all_pkl_files:
        # If no PKL files at all, show a warning
        st.sidebar.warning(f"No PKL files found in {MODELS_DIR}")
        return []
    
    # Log all found files for debugging
    with st.sidebar.expander("Debug: All PKL files in models directory"):
        for f in all_pkl_files:
            st.write(os.path.basename(f))
    
    # Filter out vectorizer files and only return model files
    models = [os.path.basename(model) for model in all_pkl_files 
              if not model.endswith("_vectorizer.pkl") and not model.endswith("active_model.pkl") 
              and not model.endswith("active_vectorizer.pkl")]
    return [model.replace(".pkl", "") for model in models]

# Function to get vectorizer path for a model
def get_vectorizer_path(model_name):
    # Debug information about the model we're looking for
    st.sidebar.write(f"Debug: Looking for vectorizer for model: {model_name}")
    
    # Try different possible naming patterns for the vectorizer
    possible_paths = [
        os.path.join(MODELS_DIR, f"{model_name}_vectorizer.pkl"),  # model_name_vectorizer.pkl
        os.path.join(MODELS_DIR, "vectorizer.pkl"),                # generic vectorizer.pkl
        os.path.join(MODELS_DIR, "active_vectorizer.pkl")          # active_vectorizer.pkl
    ]
    
    # Check each path and log results
    for path in possible_paths:
        exists = os.path.exists(path)
        st.sidebar.write(f"Debug: Checking {os.path.basename(path)} - {'Found' if exists else 'Not found'}")
        if exists:
            return path
    
    # If no vectorizer found, look for any vectorizer file in the directory
    vectorizer_files = glob.glob(os.path.join(MODELS_DIR, "*vectorizer*.pkl"))
    if vectorizer_files:
        st.sidebar.warning(f"Using first available vectorizer: {os.path.basename(vectorizer_files[0])}")
        return vectorizer_files[0]
    
    return None

# Function to load JSON data from processed directory
def load_processed_data(category=None):
    data = []
    if category:
        # Load data from specific category
        category_path = os.path.join(PROCESSED_DIR, category)
        if os.path.exists(category_path):
            json_files = glob.glob(os.path.join(category_path, "*.json"))
            for file in json_files:
                with open(file, 'r') as f:
                    try:
                        doc = json.load(f)
                        doc['file_path'] = file
                        data.append(doc)
                    except json.JSONDecodeError:
                        st.warning(f"Could not parse JSON from {file}")
    else:
        # Load all categories
        categories = [d for d in os.listdir(PROCESSED_DIR) if os.path.isdir(os.path.join(PROCESSED_DIR, d))]
        for category in categories:
            category_data = load_processed_data(category)
            data.extend(category_data)
    
    return data

# Function to create dataframe from JSON data
def create_df_from_json(data):
    df = pd.DataFrame(data)
    return df

# Load or initialize vectorizer globally to avoid the NameError
try:
    with open(os.path.join(MODELS_DIR, "active_vectorizer.pkl"), "rb") as f:
        vectorizer = pickle.load(f)
    st.sidebar.success("Vectorizer loaded successfully")
except:
    vectorizer = None
    st.sidebar.warning("No vectorizer loaded. Please train a model first.")

# Load or initialize model globally
try:
    with open(os.path.join(MODELS_DIR, "active_model.pkl"), "rb") as f:
        model = pickle.load(f)
    st.sidebar.success("Model loaded successfully")
except:
    model = None
    st.sidebar.warning("No model loaded. Please train a model first.")

# Sidebar for navigation
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", ["Explore Data", "Train Model", "Classify Documents"])

# Function to clear notifications
def clear_notifications():
    if 'notifications' in st.session_state:
        del st.session_state['notifications']

if page == "Explore Data":
    st.header("Explore Processed Publications Data")
    
    # Get available categories
    categories = [d for d in os.listdir(PROCESSED_DIR) if os.path.isdir(os.path.join(PROCESSED_DIR, d))]
    
    if not categories:
        st.warning("No data categories found in the processed directory.")
    else:
        st.write(f"Found {len(categories)} categories: {', '.join(categories)}")
        
        selected_category = st.selectbox("Select a category to explore:", ["All"] + categories)
        
        if selected_category == "All":
            st.write("Loading data from all categories...")
            data = []
            for category in categories:
                category_data = load_processed_data(category)
                st.write(f"Loaded {len(category_data)} documents from {category}")
                data.extend(category_data)
        else:
            data = load_processed_data(selected_category)
            st.write(f"Loaded {len(data)} documents from {selected_category}")
        
        if data:
            df = create_df_from_json(data)
            
            # Display sample of data
            st.subheader("Data Sample")
            st.dataframe(df[['title', 'category', 'url', 'published']].head())
            
            # Data statistics
            st.subheader("Data Statistics")
            if 'category' in df.columns:
                category_counts = df['category'].value_counts()
                st.write("Documents per category:")
                st.bar_chart(category_counts)
            
            # Content length analysis
            if 'content' in df.columns:
                df['content_length'] = df['content'].apply(len)
                st.write("Content length distribution:")
                fig, ax = plt.subplots()
                sns.histplot(df['content_length'], ax=ax)
                st.pyplot(fig)
            
            # View specific document
            st.subheader("View Document Details")
            if len(df) > 0:
                document_idx = st.selectbox("Select document:", range(len(df)), 
                                            format_func=lambda i: df.iloc[i]['title'] if 'title' in df.columns else f"Document {i}")
                
                st.write("Title:", df.iloc[document_idx].get('title', 'N/A'))
                st.write("Category:", df.iloc[document_idx].get('category', 'N/A'))
                st.write("Published:", df.iloc[document_idx].get('published', 'N/A'))
                st.write("URL:", df.iloc[document_idx].get('url', 'N/A'))
                
                with st.expander("View Content"):
                    st.write(df.iloc[document_idx].get('content', 'No content available'))
                
                with st.expander("View Processed Content"):
                    st.write(df.iloc[document_idx].get('processed_content', 'No processed content available'))

elif page == "Train Model":
    st.header("Train a Classification Model")
    
    # Clear previous notifications when entering this page
    clear_notifications()
    
    # Get available categories
    categories = [d for d in os.listdir(PROCESSED_DIR) if os.path.isdir(os.path.join(PROCESSED_DIR, d))]
    
    if not categories:
        st.warning("No data categories found in the processed directory.")
    else:
        st.write(f"Found {len(categories)} categories: {', '.join(categories)}")
        
        # Select categories for training
        selected_categories = st.multiselect("Select categories for training:", categories, default=categories)
        
        if selected_categories:
            # Load data from selected categories
            train_data = []
            for category in selected_categories:
                category_data = load_processed_data(category)
                st.write(f"Loaded {len(category_data)} documents from {category}")
                train_data.extend(category_data)
            
            if train_data:
                df = create_df_from_json(train_data)
                
                # Display sample of training data
                st.subheader("Training Data Sample")
                st.dataframe(df[['title', 'category', 'url']].head())
                
                # Model selection
                model_type = st.selectbox(
                    "Select classification model",
                    ["Naive Bayes", "Logistic Regression", "SVM", "Random Forest", "Best Model"]
                )
                
                # Feature selection
                feature_column = st.selectbox("Select feature column", 
                                             ["processed_content", "content"], 
                                             index=0)
                
                # Additional parameters
                test_size = st.slider("Test data percentage", 10, 50, 20) / 100
                max_features = st.slider("Maximum features for TF-IDF", 1000, 10000, 5000)
                
                # Additional parameters for specific models
                if model_type == "Random Forest":
                    n_estimators = st.slider("Number of trees", 10, 200, 100)
                    max_depth = st.slider("Maximum depth of trees", 5, 50, 20)
                
                # Model name
                model_name = st.text_input("Model name", f"{model_type.lower().replace(' ', '_')}_model")
                
                # Train button
                if st.button("Train Model"):
                    with st.spinner("Training model..."):
                        # Check if data is valid
                        if 'category' not in df.columns:
                            st.error("Training data must include 'category' column")
                        elif feature_column not in df.columns:
                            st.error(f"Selected feature column '{feature_column}' not found in data")
                        else:
                            # Preprocess data
                            X = df[feature_column].fillna("")
                            y = df['category']
                            
                            # Split data
                            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=test_size, random_state=42)
                            
                            # Vectorize text
                            current_vectorizer = TfidfVectorizer(max_features=max_features)
                            X_train_vec = current_vectorizer.fit_transform(X_train)
                            X_test_vec = current_vectorizer.transform(X_test)
                            
                            # For Best Model, train multiple models and select the best
                            if model_type == "Best Model":
                                models = {
                                    "Naive Bayes": MultinomialNB(),
                                    "Logistic Regression": LogisticRegression(max_iter=1000),
                                    "SVM": SVC(probability=True),
                                    "Random Forest": RandomForestClassifier(n_estimators=100, max_depth=20)
                                }
                                
                                st.write("Training and comparing multiple models...")
                                results = []
                                
                                # Train each model and evaluate
                                for model_name, model_instance in models.items():
                                    start_time = time.time()
                                    model_instance.fit(X_train_vec, y_train)
                                    train_time = time.time() - start_time
                                    
                                    # Predict on test set
                                    y_pred = model_instance.predict(X_test_vec)
                                    accuracy = accuracy_score(y_test, y_pred)
                                    
                                    # Cross-validation for more robust evaluation
                                    cv_scores = cross_val_score(model_instance, X_train_vec, y_train, cv=5)
                                    
                                    results.append({
                                        "model_name": model_name,
                                        "model": model_instance,
                                        "accuracy": accuracy,
                                        "cv_mean": np.mean(cv_scores),
                                        "train_time": train_time
                                    })
                                
                                # Display results in a table
                                results_df = pd.DataFrame(results)
                                results_df = results_df[["model_name", "accuracy", "cv_mean", "train_time"]]
                                st.subheader("Model Comparison")
                                st.dataframe(results_df)
                                
                                # Select best model (highest accuracy)
                                best_result = max(results, key=lambda x: x["accuracy"])
                                current_model = best_result["model"]
                                best_model_name = best_result["model_name"]
                                
                                # Store model type information for later reference
                                model_info = {
                                    "model_type": best_model_name,
                                    "accuracy": best_result["accuracy"],
                                    "training_time": best_result["train_time"],
                                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                                }
                                
                                # Update model type for naming
                                model_type = best_model_name
                                
                                # Display a prominent notification about the best model
                                # This will appear right after selection, before the evaluation section
                                st.markdown("---")
                                st.success(f"✅ Best model selected: {best_model_name} with accuracy {best_result['accuracy']:.4f}")
                                st.info(f"This {best_model_name} model will be set as the active model for classification")
                                st.session_state['best_model_name'] = best_model_name
                                st.session_state['best_model_accuracy'] = best_result['accuracy']
                                st.markdown("---")
                                
                            else:
                                # Select model based on user choice
                                if model_type == "Naive Bayes":
                                    current_model = MultinomialNB()
                                elif model_type == "Logistic Regression":
                                    current_model = LogisticRegression(max_iter=1000)
                                elif model_type == "SVM":
                                    current_model = SVC(probability=True)
                                elif model_type == "Random Forest":
                                    current_model = RandomForestClassifier(n_estimators=n_estimators, max_depth=max_depth)
                                
                                # Train model
                                current_model.fit(X_train_vec, y_train)
                                
                                # Store model type information for later reference
                                model_info = {
                                    "model_type": model_type,
                                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
                                }
                                
                                # Store in session state
                                st.session_state['best_model_name'] = None
                            
                            # Evaluate
                            y_pred = current_model.predict(X_test_vec)
                            accuracy = accuracy_score(y_test, y_pred)
                            report = classification_report(y_test, y_pred)
                            
                            st.success(f"Model trained with accuracy: {accuracy:.2f}")
                            st.text("Classification Report:")
                            st.text(report)
                            
                            # Display confusion matrix
                            cm = confusion_matrix(y_test, y_pred)
                            unique_labels = sorted(set(np.unique(y_test)) | set(np.unique(y_pred)))
                            
                            # Check if there's only one unique label to avoid warning
                            if len(unique_labels) == 1:
                                st.warning(f"Only one label ({unique_labels[0]}) found in predictions. Confusion matrix will be trivial.")
                                cm = np.array([[len(y_test)]])
                            else:
                                cm = confusion_matrix(y_test, y_pred, labels=unique_labels)
                            
                            fig, ax = plt.subplots(figsize=(10, 8))
                            sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                                        xticklabels=unique_labels, yticklabels=unique_labels)
                            plt.ylabel('Actual')
                            plt.xlabel('Predicted')
                            st.pyplot(fig)
                            
                            # For Random Forest, show feature importance
                            if model_type == "Random Forest":
                                if hasattr(current_model, 'feature_importances_'):
                                    # Get feature names from vectorizer
                                    feature_names = current_vectorizer.get_feature_names_out()
                                    
                                    # Get and sort feature importances
                                    importances = current_model.feature_importances_
                                    indices = np.argsort(importances)[::-1]
                                    
                                    # Display top 20 most important features
                                    top_n = min(20, len(feature_names))
                                    top_features = [(feature_names[i], importances[i]) for i in indices[:top_n]]
                                    
                                    st.subheader("Top Features by Importance")
                                    importance_df = pd.DataFrame(top_features, columns=['Feature', 'Importance'])
                                    
                                    fig, ax = plt.subplots(figsize=(10, 6))
                                    sns.barplot(x='Importance', y='Feature', data=importance_df)
                                    plt.title('Top Features by Importance')
                                    st.pyplot(fig)
                            
                            # Save model and vectorizer
                            os.makedirs(MODELS_DIR, exist_ok=True)
                            
                            # Ensure model name doesn't have spaces and ends with .pkl
                            safe_model_name = model_name.replace(" ", "_")
                            if not safe_model_name.endswith(".pkl"):
                                safe_model_name = safe_model_name.replace(".pkl", "")
                            
                            # Save the model
                            model_file_path = os.path.join(MODELS_DIR, f"{safe_model_name}.pkl")
                            with open(model_file_path, "wb") as f:
                                pickle.dump(current_model, f)
                            
                            # Save the vectorizer with a consistent naming pattern
                            vectorizer_file_path = os.path.join(MODELS_DIR, f"{safe_model_name}_vectorizer.pkl")
                            with open(vectorizer_file_path, "wb") as f:
                                pickle.dump(current_vectorizer, f)
                            
                            # Save as active model and active model info
                            with open(os.path.join(MODELS_DIR, "active_model.pkl"), "wb") as f:
                                pickle.dump(current_model, f)
                            with open(os.path.join(MODELS_DIR, "active_vectorizer.pkl"), "wb") as f:
                                pickle.dump(current_vectorizer, f)
                            with open(os.path.join(MODELS_DIR, "active_model_info.json"), "w") as f:
                                json.dump(model_info, f)
                            
                            # Update global variables without using global keyword
                            # We'll use st.session_state instead for better state management
                            st.session_state.vectorizer = current_vectorizer
                            st.session_state.model = current_model
                            
                            # Update the module-level variables too for backward compatibility
                            globals()['vectorizer'] = current_vectorizer
                            globals()['model'] = current_model
                            
                            # Final success message should be different depending on whether we used Best Model
                            if st.session_state.get('best_model_name'):
                                # For Best Model, refer to the selected model
                                st.success(f"Best model ({st.session_state['best_model_name']}) saved as '{safe_model_name}' and set as active!")
                                if 'best_model_accuracy' in st.session_state:
                                    st.success(f"Model accuracy: {st.session_state['best_model_accuracy']:.4f}")
                            else:
                                # For regular models
                                st.success(f"Model '{safe_model_name}' saved successfully and set as active model!")
                                st.success(f"Model accuracy: {accuracy:.4f}")
                            
                            # Save details to session state for persistence between page refreshes
                            st.session_state['notifications'] = {
                                'model_name': safe_model_name,
                                'model_type': model_type,
                                'accuracy': accuracy,
                                'timestamp': time.strftime("%Y-%m-%d %H:%M:%S")
                            }
                            
                            # Technical details about where files are saved
                            with st.expander("Technical Details"):
                                st.info(f"Model saved to: {model_file_path}")
                                st.info(f"Vectorizer saved to: {vectorizer_file_path}")
                                st.info("Please refresh the page if you want to use the new model for classification right away.")

elif page == "Classify Documents":
    st.header("Classify New Documents")
    
    # Display current active model information
    active_model_info_path = os.path.join(MODELS_DIR, "active_model_info.json")
    if os.path.exists(active_model_info_path):
        try:
            with open(active_model_info_path, "r") as f:
                model_info = json.load(f)
            
            # Display model info in a nice format
            st.sidebar.markdown("### 🔍 Current Active Model")
            st.sidebar.markdown(f"**Type:** {model_info.get('model_type', 'Unknown')}")
            if 'accuracy' in model_info:
                st.sidebar.markdown(f"**Accuracy:** {model_info.get('accuracy', 0):.4f}")
            st.sidebar.markdown(f"**Created:** {model_info.get('timestamp', 'Unknown')}")
            
            # Also show at the top of the main panel
            st.info(f"Currently using: {model_info.get('model_type', 'Unknown')} model")
        except Exception as e:
            st.sidebar.warning(f"Could not load model info: {str(e)}")
    
    # Display diagnostic information about models directory
    st.sidebar.markdown("### Model Directory Info")
    if os.path.exists(MODELS_DIR):
        st.sidebar.success(f"Models directory exists: {MODELS_DIR}")
        all_files = os.listdir(MODELS_DIR)
        st.sidebar.write(f"Total files in directory: {len(all_files)}")
        pkl_files = [f for f in all_files if f.endswith('.pkl')]
        st.sidebar.write(f"PKL files: {', '.join(pkl_files) if pkl_files else 'None'}")
    else:
        st.sidebar.error(f"Models directory does not exist: {MODELS_DIR}")
        os.makedirs(MODELS_DIR, exist_ok=True)
        st.sidebar.info(f"Created models directory: {MODELS_DIR}")
    
    # Check if we have a model and vectorizer loaded
    if model is None or vectorizer is None:
        # Try to load active model if it exists
        try:
            active_model_path = os.path.join(MODELS_DIR, "active_model.pkl")
            active_vectorizer_path = os.path.join(MODELS_DIR, "active_vectorizer.pkl")
            
            if os.path.exists(active_model_path) and os.path.exists(active_vectorizer_path):
                with open(active_model_path, "rb") as f:
                    model = pickle.load(f)
                with open(active_vectorizer_path, "rb") as f:
                    vectorizer = pickle.load(f)
                st.success("Active model loaded successfully")
            else:
                missing = []
                if not os.path.exists(active_model_path):
                    missing.append("active_model.pkl")
                if not os.path.exists(active_vectorizer_path):
                    missing.append("active_vectorizer.pkl")
                raise FileNotFoundError(f"Missing files: {', '.join(missing)}")
        except Exception as e:
            # If no active model, check for available models
            available_models = get_available_models()
            if not available_models:
                st.error("No classification models found. Please train a model first.")
                st.info("First go to 'Train Model' tab to create a model using your data.")
                st.stop()
            else:
                st.warning(f"No active model set or error loading it: {str(e)}")
                st.warning("Please select a model:")
                selected_model = st.selectbox("Select model to use:", available_models)
                
                if st.button("Use This Model"):
                    try:
                        model_path = os.path.join(MODELS_DIR, f"{selected_model}.pkl")
                        
                        # Find vectorizer using the helper function
                        vectorizer_path = get_vectorizer_path(selected_model)
                        
                        if not os.path.exists(model_path):
                            st.error(f"Model file not found: {model_path}")
                            st.stop()
                            
                        if vectorizer_path is None:
                            st.error(f"No vectorizer found for model '{selected_model}'. Please retrain the model.")
                            st.info("Training a new model automatically saves both the model and its vectorizer.")
                            
                            # Extra help for users - check if there are any vectorizer files at all
                            any_vectorizer = glob.glob(os.path.join(MODELS_DIR, "*vectorizer*.pkl"))
                            if any_vectorizer:
                                st.info(f"Found these vectorizer files: {', '.join([os.path.basename(v) for v in any_vectorizer])}")
                                
                                # Offer to use any available vectorizer as a fallback
                                if st.button("Use first available vectorizer (may not work correctly)"):
                                    vectorizer_path = any_vectorizer[0]
                                else:
                                    st.stop()
                            else:
                                st.stop()
                        
                        # Load model and vectorizer
                        with open(model_path, "rb") as f:
                            model = pickle.load(f)
                        with open(vectorizer_path, "rb") as f:
                            vectorizer = pickle.load(f)
                        
                        # Save as active model
                        with open(os.path.join(MODELS_DIR, "active_model.pkl"), "wb") as f:
                            pickle.dump(model, f)
                        with open(os.path.join(MODELS_DIR, "active_vectorizer.pkl"), "wb") as f:
                            pickle.dump(vectorizer, f)
                        
                        st.success(f"Model '{selected_model}' loaded and set as active")
                        st.info(f"Using vectorizer from: {os.path.basename(vectorizer_path)}")
                        
                        # Replace deprecated experimental_rerun with rerun
                        st.rerun()
                    except Exception as e:
                        st.error(f"Error loading model: {str(e)}")
                        import traceback
                        st.error(f"Traceback: {traceback.format_exc()}")
                        st.stop()
                st.stop()
    
    # Input methods for classification
    st.subheader("Classify Text or Documents")
    input_method = st.radio("Choose input method", ["Text Input", "JSON Upload", "Use Existing Documents"])
    
    if input_method == "Text Input":
        # Text input for classification
        text_input = st.text_area("Enter text to classify:", height=200)
        
        if st.button("Classify") and text_input:
            with st.spinner("Classifying..."):
                # Transform text and predict
                text_vec = vectorizer.transform([text_input])
                prediction = model.predict(text_vec)[0]
                
                try:
                    # Get probability if available
                    proba = model.predict_proba(text_vec)[0]
                    max_proba = max(proba) * 100
                    st.success(f"Classification: {prediction} (Confidence: {max_proba:.2f}%)")
                    
                    # Show probability distribution
                    classes = model.classes_
                    proba_df = pd.DataFrame({
                        'Class': classes,
                        'Probability': proba
                    })
                    fig, ax = plt.subplots(figsize=(10, 6))
                    sns.barplot(x='Class', y='Probability', data=proba_df)
                    plt.title('Classification Probability Distribution')
                    plt.ylim(0, 1)
                    st.pyplot(fig)
                except:
                    st.success(f"Classification: {prediction}")
    
    elif input_method == "JSON Upload":
        # JSON file uploader
        uploaded_file = st.file_uploader("Upload JSON file(s) to classify", type=["json"], accept_multiple_files=True)
        
        if uploaded_file:
            all_results = []
            
            for file in uploaded_file:
                try:
                    # Load JSON data
                    content = file.read().decode()
                    data = json.loads(content)
                    
                    # Check if content or processed_content is available
                    text_to_classify = data.get('processed_content', data.get('content', ''))
                    
                    if not text_to_classify:
                        st.warning(f"No content found in file {file.name}")
                        continue
                    
                    # Classify text
                    text_vec = vectorizer.transform([text_to_classify])
                    prediction = model.predict(text_vec)[0]
                    
                    # Add prediction to data
                    data['predicted_category'] = prediction
                    
                    # Add probabilities if available
                    try:
                        proba = model.predict_proba(text_vec)[0]
                        for i, class_name in enumerate(model.classes_):
                            data[f"probability_{class_name}"] = float(proba[i])
                    except:
                        pass
                    
                    all_results.append(data)
                    
                except Exception as e:
                    st.error(f"Error processing file {file.name}: {str(e)}")
            
            if all_results:
                st.success(f"Classified {len(all_results)} documents")
                
                # Display results
                for i, result in enumerate(all_results):
                    with st.expander(f"Document {i+1}: {result.get('title', 'Untitled')}"):
                        st.write("Predicted Category:", result.get('predicted_category', 'Unknown'))
                        st.write("Original Category:", result.get('category', 'Unknown'))
                        
                        # Show probabilities if available
                        proba_cols = [c for c in result.keys() if c.startswith('probability_')]
                        if proba_cols:
                            proba_data = {c.replace('probability_', ''): result[c]}
                            proba_df = pd.DataFrame(list(proba_data.items()), columns=['Class', 'Probability'])
                            fig, ax = plt.subplots(figsize=(10, 4))
                            sns.barplot(x='Class', y='Probability', data=proba_df)
                            plt.title('Classification Probability Distribution')
                            plt.ylim(0, 1)
                            st.pyplot(fig)
                
                # Option to download results
                if st.button("Download Results as JSON"):
                    json_str = json.dumps(all_results, indent=2)
                    st.download_button(
                        label="Download JSON",
                        data=json_str,
                        file_name="classification_results.json",
                        mime="application/json"
                    )
    
    else:  # Use Existing Documents
        # Get available categories
        categories = [d for d in os.listdir(PROCESSED_DIR) if os.path.isdir(os.path.join(PROCESSED_DIR, d))]
        
        if not categories:
            st.warning("No data categories found in the processed directory.")
        else:
            # Select a category
            selected_category = st.selectbox("Select a category to classify documents from:", categories)
            
            if selected_category:
                # Load documents from category
                documents = load_processed_data(selected_category)
                
                if not documents:
                    st.warning(f"No documents found in category {selected_category}")
                else:
                    st.write(f"Found {len(documents)} documents in category {selected_category}")
                    
                    # Select number of documents to classify
                    num_docs = st.slider("Number of documents to classify", 1, min(50, len(documents)), 5)
                    
                    # Select documents randomly
                    import random
                    selected_docs = random.sample(documents, num_docs)
                    
                    if st.button("Classify Selected Documents"):
                        results = []
                        
                        for doc in selected_docs:
                            # Get content to classify
                            text_to_classify = doc.get('processed_content', doc.get('content', ''))
                            
                            if not text_to_classify:
                                st.warning(f"No content found for document {doc.get('title', 'Untitled')}")
                                continue
                            
                            # Classify text
                            text_vec = vectorizer.transform([text_to_classify])
                            prediction = model.predict(text_vec)[0]
                            
                            # Add results
                            result = {
                                'title': doc.get('title', 'Untitled'),
                                'url': doc.get('url', ''),
                                'actual_category': doc.get('category', 'Unknown'),
                                'predicted_category': prediction,
                                'match': prediction == doc.get('category', '')
                            }
                            
                            # Add probabilities if available
                            try:
                                proba = model.predict_proba(text_vec)[0]
                                for i, class_name in enumerate(model.classes_):
                                    result[f"probability_{class_name}"] = float(proba[i])
                            except:
                                pass
                            
                            results.append(result)
                        
                        # Display results
                        if results:
                            # Convert to dataframe for better display
                            results_df = pd.DataFrame(results)
                            
                            # Calculate accuracy
                            accuracy = results_df['match'].mean() * 100
                            st.success(f"Classification accuracy: {accuracy:.2f}%")
                            
                            # Display results table
                            st.dataframe(results_df[['title', 'actual_category', 'predicted_category', 'match']])
                            
                            # Display confusion matrix
                            if len(results) > 1:
                                from sklearn.metrics import confusion_matrix
                                y_true = results_df['actual_category']
                                y_pred = results_df['predicted_category']
                                
                                # Get all unique labels from both true and predicted values
                                unique_labels = sorted(set(y_true) | set(y_pred))
                                
                                # Check if there's only one unique label
                                if len(unique_labels) == 1:
                                    st.warning(f"Only one label ({unique_labels[0]}) found in predictions. Confusion matrix will be trivial.")
                                    cm = np.array([[len(y_true)]])
                                else:
                                    cm = confusion_matrix(y_true, y_pred, labels=unique_labels)
                                
                                fig, ax = plt.subplots(figsize=(10, 8))
                                sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', 
                                            xticklabels=unique_labels, yticklabels=unique_labels)
                                plt.ylabel('Actual')
                                plt.xlabel('Predicted')
                                st.pyplot(fig)

# Footer
st.markdown("---")
st.markdown("Coventry Publications Classification System © 2023")
