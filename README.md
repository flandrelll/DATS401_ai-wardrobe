# AI Wardrobe

**An AI-powered digital wardrobe and interactive data visualization application**

Developed by Ruofei (Sophia) Du as a Data Visualization course final project at The George Washington University.

## Live Application

- Web Application: https://aiwardrobe.streamlit.app/
- GitHub Repository: https://github.com/flandrelll/DATS401_ai-wardrobe
- Model Server: https://huggingface.co/spaces/Flandre-Bot/ai-wardrobe-server

Access to private repositories, applications, or model services may require authorization.

---

## 1. Project Overview

AI Wardrobe is an intelligent digital wardrobe application that transforms garment photographs and clothing labels into structured wardrobe records and interactive visualizations.

Manually organizing clothing information can be time-consuming. Users often need to record garment categories, colors, brands, materials, purchase information, and care instructions individually.

This project explores how computer vision, optical character recognition (OCR), structured data processing, and interactive visualization can simplify this process.

The application combines AI-assisted garment recognition with human verification, personal wardrobe management, spending analytics, and transparent model evaluation.

### Project Objectives

- Reduce manual wardrobe data entry through AI-assisted recognition.
- Transform unstructured images and text into structured garment profiles.
- Visualize wardrobe composition and personal style preferences.
- Explore purchasing patterns and spending behavior.
- Communicate model performance, uncertainty, and limitations.
- Demonstrate an end-to-end deployed AI application.

---

## 2. Application Features

The application contains four main tabs.

### 2.1 AI Scanner

The AI Scanner allows users to upload garment photographs and obtain predictions for:

- Garment category
- Color
- Style
- Pattern

The application displays ranked candidate labels and relative matching scores.

Users can also upload photographs of brand labels and care labels. The OCR system extracts text, recognition scores, and text locations.

A rule-based parsing module attempts to extract structured information, including:

- Brand
- Size
- Material composition
- Country of origin
- Care instructions

Users can review and manually correct AI-generated information before saving a garment profile.

This human-in-the-loop approach prevents AI predictions from being treated as automatically verified facts.

### 2.2 My Wardrobe

My Wardrobe provides a visual overview of the selected clothing collection.

Available visualizations include:

- Category distribution using a donut chart
- Personal style distribution
- Wardrobe color palette
- Pattern distribution
- Brand distribution
- Garment image gallery

Two collection modes are available:

**Personal Wardrobe**

Contains garment records created and reviewed by the user.

**Demo Collection**

Contains 30 catalog-based example garments with additional synthetic attributes for visualization purposes.

The Demo Collection is separate from personal wardrobe records.

### 2.3 Timeline & Analytics

This tab explores purchasing behavior and recorded garment prices.

Available visualizations include:

- Monthly spending bar chart
- Spending by category
- Spending by brand
- Purchase price histogram
- Price comparison by category using box plots
- Purchase timeline using an interactive scatter plot

Users can filter the collection by garment category and purchase year.

Summary indicators include:

- Total recorded spending
- Average garment price
- Number of garments
- Highest recorded price

Missing prices and dates are handled separately rather than automatically being interpreted as zero.

### 2.4 Model Lab

Model Lab presents the experimental evaluation of the garment recognition model.

It includes:

- Category and color accuracy
- Macro F1 scores
- Exact-match and grouped-label comparisons
- Confusion matrices
- Per-class recall
- Top-K accuracy, when candidate rankings are available
- Matching score analysis
- Misclassification analysis
- Request latency analysis
- Downloadable evaluation results

The purpose of Model Lab is to communicate not only successful predictions but also model uncertainty, classification errors, and evaluation limitations.

---

## 3. System Architecture

AI Wardrobe uses a client-server architecture that separates user interface development from machine learning inference.

```text
                         USER
                           |
                           v
                 Streamlit Frontend
                           |
             +-------------+-------------+
             |                           |
             v                           v
       FastAPI Server              Wardrobe Storage
       Hugging Face Space          SQLite / Session State
             |
       +-----+------+
       |            |
       v            v
 FashionSigLIP   PaddleOCR
       |            |
       +-----+------+
             |
             v
     Structured Predictions
             |
             v
       Human Verification
             |
             v
     Garment Profile & Dashboard
```

### Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Backend API | FastAPI |
| Garment Recognition | Marqo FashionSigLIP |
| Optical Character Recognition | PaddleOCR |
| Data Visualization | Plotly |
| Image Processing | Pillow |
| Local Database | SQLite |
| Online Session Storage | Streamlit Session State |
| Model Hosting | Hugging Face Spaces |
| Frontend Hosting | Streamlit Community Cloud |
| Version Control | Git and GitHub |

The frontend communicates with the backend through HTTP requests. This architecture allows the frontend and model server to be deployed independently.

---

## 4. Machine Learning Models

### 4.1 FashionSigLIP

Model: Marqo FashionSigLIP

https://huggingface.co/Marqo/marqo-fashionSigLIP

FashionSigLIP is a pretrained vision-language model specialized for fashion-related image and text representations.

The application uses image-text similarity to compare uploaded garment images with candidate attribute descriptions.

It supports recognition of garment categories, colors, styles, and patterns without requiring users to manually annotate every image.

The returned matching scores are relative model scores, not calibrated probabilities of prediction correctness.

### 4.2 PaddleOCR

https://github.com/PaddlePaddle/PaddleOCR

PaddleOCR is used to detect and recognize text appearing on garment labels.

The application uses OCR output to support the extraction of brand information, garment sizes, fabric composition, manufacturing information, and care instructions.

A rule-based post-processing module converts recognized text into structured fields when possible.

OCR results remain editable because small text, complex layouts, lighting conditions, and fabric textures can affect recognition accuracy.

### 4.3 Model Training Scope

This project integrates existing pretrained models.

The models were not trained from scratch or fine-tuned as part of this project.

The primary contribution is the integration of model inference, structured information extraction, interactive visualization, evaluation, and application deployment.

---

## 5. Data Sources

### 5.1 Catalog Evaluation Dataset

The garment evaluation dataset was sampled from:

Fashion Product Images Small

https://huggingface.co/datasets/benitomartin/fashion-product-images-small-384x512

The evaluation subset contains 30 garment images across six balanced categories.

| Category | Number of Images |
|---|---:|
| Dress | 5 |
| Skirt | 5 |
| T-shirt | 5 |
| Shirt | 5 |
| Pants | 5 |
| Jacket | 5 |
| Total | 30 |

Original category and color annotations are used as reference labels for quantitative evaluation.

The dataset manifest records sample identifiers, source information, and reference annotations.

### 5.2 Synthetic Demonstration Data

Additional attributes are generated for demonstration purposes using a fixed random seed.

These may include:

- Style
- Pattern
- Brand
- Size
- Material
- Purchase price
- Purchase date

Synthetic attributes are intentionally distributed unevenly to demonstrate meaningful comparisons across wardrobe categories and purchasing patterns.

These values do not necessarily describe the original catalog products.

**Synthetic demonstration data is never used as ground truth for model evaluation.**

### 5.3 Image Availability

Original catalog images are excluded from the public deployment because redistribution permissions have not been confirmed.

The online application generates clearly labeled illustrative garment previews instead.

The evaluation results were produced using the original catalog images, not the illustrative previews.

Private user images and local wardrobe databases are not committed to the repository.

---

## 6. Experimental Evaluation

A batch evaluation was conducted using the 30-image catalog subset.

Each image was submitted to the garment recognition API, and the resulting predictions, candidate labels, matching scores, and request latency were recorded.

### Evaluation Results

| Metric | Result |
|---|---:|
| Evaluation samples | 30 |
| Successful API requests | 30/30 |
| API request success rate | 100% |
| Exact-match category accuracy | 50.0% |
| Grouped-label category accuracy | 80.0% |
| Exact-match color accuracy | 56.7% |
| Grouped-label color accuracy | 70.0% |
| Mean request latency | Approximately 0.64 seconds |

### Label Taxonomy Analysis

The source dataset and the pretrained model use different label taxonomies.

For example:

- Jeans and Trousers may correspond to Pants.
- Shirt and Blouse can be grouped into a broader category.
- Navy can be grouped under Blue.
- Cream and Ivory can be combined into a broader color group.

Both exact-match and grouped-label results are presented to demonstrate how evaluation depends on the definition and granularity of class labels.

Grouped-label mappings were developed after inspecting the evaluation results and are therefore exploratory.

The higher grouped accuracy does not represent improvement in model weights or independently validated performance.

### Observations

Dress and Skirt achieved strong recognition performance on the selected subset.

Some classification errors occurred among visually related upper-body garment categories, including shirts, T-shirts, vests, and jackets.

The first API request also showed substantially higher latency than most subsequent requests.

Request latency includes client preprocessing, network communication, and server response time. It does not represent isolated model inference time.

### Evaluation Files

- `data/evaluation/catalog_test/ground_truth.csv`
- `evaluation/evaluate_garments.py`
- `evaluation/results/garment_predictions.csv`

The Model Lab dashboard calculates its metrics directly from the recorded evaluation results.

OCR functionality was tested qualitatively. A separate comprehensive quantitative OCR evaluation is outside the current project scope.

---

## 7. Repository Structure

```text
DATS401_ai-wardrobe/
|
|-- .streamlit/
|   `-- config.toml
|
|-- client/
|   |-- app.py
|   |-- requirements.txt
|   |-- utils/
|   |   |-- api_client.py
|   |   |-- catalog_preview.py
|   |   |-- demo_assets.py
|   |   |-- label_parser.py
|   |   |-- storage.py
|   |   `-- ui.py
|   `-- views/
|       |-- analytics.py
|       |-- garment_profile.py
|       |-- label_scanner.py
|       |-- model_lab.py
|       `-- wardrobe_overview.py
|
|-- server/
|   |-- main.py
|   |-- requirements.txt
|   `-- models/
|
|-- data/
|   `-- evaluation/
|       `-- catalog_test/
|           `-- ground_truth.csv
|
|-- evaluation/
|   |-- download_testset.py
|   |-- evaluate_garments.py
|   `-- results/
|       `-- garment_predictions.csv
|
|-- .gitignore
`-- README.md
```

Local images, private credentials, model weights, and personal wardrobe databases are excluded from version control.

---

## 8. Local Installation

Python 3.11 is recommended.

The frontend and backend can be run independently.

### 8.1 Clone the Repository

```bash
git clone https://github.com/flandrelll/DATS401_ai-wardrobe.git
cd DATS401_ai-wardrobe
```

Repository access is required if the project is private.

### 8.2 Create the Client Environment

```bash
conda create -n ai-wardrobe python=3.11 -y
conda activate ai-wardrobe
python -m pip install -r client/requirements.txt
```

### 8.3 Option A: Connect to the Hosted Model Server

Create the following configuration file locally:

```text
.streamlit/secrets.toml
```

Example configuration:

```toml
API_URL = "https://flandre-bot-ai-wardrobe-server.hf.space"
HF_TOKEN = "YOUR_AUTHORIZED_READ_TOKEN"
```

A valid token with access to the private model server is required.

Never commit actual access tokens to GitHub.

### 8.4 Option B: Run the Model Server Locally

Create a separate Python environment for the server.

```bash
conda create -n wardrobe-server python=3.11 -y
conda activate wardrobe-server
python -m pip install -r server/requirements.txt
```

From the repository root, start the FastAPI server:

```bash
python -m uvicorn server.main:app --host 127.0.0.1 --port 7860 --workers 1
```

The pretrained model weights and OCR resources may need to be downloaded during initialization.

Server health endpoint:

```text
http://127.0.0.1:7860/health
```

Interactive API documentation:

```text
http://127.0.0.1:7860/docs
```

To connect the frontend to the local server, configure:

```toml
API_URL = "http://127.0.0.1:7860"
HF_TOKEN = ""
```

### 8.5 Start the Frontend

Open another terminal and activate the client environment.

```bash
conda activate ai-wardrobe
```

For Windows PowerShell, enable local persistent storage:

```powershell
$env:WARDROBE_MODE = "local"
python -m streamlit run client/app.py --server.address 127.0.0.1
```

For macOS or Linux:

```bash
WARDROBE_MODE=local python -m streamlit run client/app.py --server.address 127.0.0.1
```

The application will normally be available at:

http://localhost:8501

Use the URL displayed in the terminal if that port is already occupied.

### 8.6 Run the Demonstration Mode Locally

Windows PowerShell:

```powershell
$env:WARDROBE_MODE = "demo"
$env:WARDROBE_PUBLIC_DEMO = "1"
python -m streamlit run client/app.py --server.address 127.0.0.1
```

Demo mode uses temporary session-based storage and illustrative garment previews.

### 8.7 Reproduce the Garment Evaluation

The recorded evaluation results are included in the repository.

Model Lab can display these results without downloading the original images or rerunning inference.

To attempt to reproduce the experiment using the source dataset:

```bash
python evaluation/download_testset.py
python evaluation/evaluate_garments.py
```

An accessible source dataset and a working model server are required.

Because the source dataset may change, download the evaluation images in a separate working copy and verify that the source identifiers and image hashes match the published experiment before comparing results.

The image download script may regenerate the evaluation manifest.

---

## 9. Online Deployment

### Frontend

The Streamlit application is hosted on Streamlit Community Cloud.

Deployment configuration:

| Setting | Value |
|---|---|
| Repository | flandrelll/DATS401_ai-wardrobe |
| Branch | main |
| Entry Point | client/app.py |
| Python Version | 3.11 |
| Storage Mode | demo |

Client dependencies are specified in `client/requirements.txt`.

The frontend connects to the remote model server using secrets configured on the hosting platform.

### Backend

The FastAPI model server is hosted on Hugging Face Spaces using a Docker-based deployment.

The server provides endpoints for:

- Health checks
- Garment image prediction
- Garment label OCR

The frontend and backend are deployed independently.

### Credential Management

The remote API URL and authorized Hugging Face access token are configured through Streamlit Secrets.

Actual tokens, local credential files, and private wardrobe data are excluded from GitHub.

---

## 10. Storage and Privacy

The application supports two storage modes.

### Local Mode

Garment profiles and uploaded garment images are stored in a local SQLite database.

The local database remains on the user's computer and is excluded from Git version control.

### Demo Mode

The deployed application stores newly added garments in Streamlit Session State.

These records are temporary and are not intended to persist across independent browser sessions.

Users can reset their session wardrobe without modifying the preset Demo Collection.

Uploaded images are transmitted to the configured model server for inference.

Users should avoid uploading sensitive or personally identifying photographs.

---

## 11. Limitations

- The garment evaluation dataset contains only 30 images.
- Catalog photographs may differ from real-world user photographs.
- The pretrained model may have been exposed to related images during training.
- Style and pattern predictions lack independently verified ground truth.
- Grouped-label evaluation is exploratory and was developed after inspecting predictions.
- Matching scores should not be interpreted as calibrated confidence probabilities.
- OCR recognition and rule-based field extraction may require manual corrections.
- Comprehensive quantitative OCR evaluation has not been completed.
- Demonstration purchase prices and additional attributes are synthetic.
- The online version does not provide permanent personal wardrobe storage.
- Hosted inference performance depends on network conditions and server availability.

---

## 12. Future Work

Potential extensions beyond the course project include:

- User authentication and persistent cloud storage
- More extensive real-world garment evaluation
- Quantitative OCR evaluation
- Improved fashion attribute recognition
- Semantic wardrobe search
- Personalized outfit recommendations
- Virtual try-on
- Garment care and maintenance tracking

These features are outside the current implementation scope.

---

## 13. Use of Generative AI

Generative AI tools were used during the development process to assist with:

- Project planning and architecture design
- Python code generation and implementation
- Debugging and dependency troubleshooting
- User interface and visualization design
- Evaluation pipeline development
- Technical documentation
- Presentation preparation

The project author directed the application requirements, selected the project scope, executed the evaluation experiments, reviewed outputs, tested functionality, and deployed the application.

Reported garment evaluation results are based on actual model API predictions rather than generated demonstration metrics.

Synthetic data used for visualization is explicitly identified and kept separate from quantitative model evaluation.

---

## 14. Acknowledgments

This project uses pretrained models, open-source libraries, and hosting services from:

- Marqo FashionSigLIP
- PaddleOCR
- Streamlit
- FastAPI
- Plotly
- Hugging Face
- Fashion Product Images Small dataset contributors

The original models, libraries, and datasets remain subject to their respective licenses and terms of use.

---

## Author

Ruofei (Sophia) Du

The George Washington University

Data Visualization Final Project

December 2026
