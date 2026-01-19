# PDF Browser Comparison Tool

A simple tool to compare how PDFs render across different browsers.

## Quick Start with Docker (Recommended)

```bash
docker-compose up --build
```

Then open http://localhost:8501 in your browser.

**Note:** Docker mode uses Chromium and Firefox. For Chrome/Edge comparison, use native installation below.

## Native Installation

### Requirements

- Python 3.8+
- Chrome, Firefox, and Edge browsers installed

### Setup

1. Clone this repository:
   ```bash
   git clone <repository-url>
   cd pdf-compare
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # macOS/Linux
   source venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Install Playwright browsers:
   ```bash
   playwright install chromium firefox
   ```

### Run

```bash
streamlit run app.py
```

Open http://localhost:8501 in your browser.

## Usage

1. Upload a PDF file (max 5 pages)
2. Wait for screenshots to be captured
3. View side-by-side comparison
4. Download all screenshots as ZIP

## How It Works

1. Uploaded PDF is served via local HTTP server
2. Playwright opens PDF in each browser's built-in viewer
3. Screenshots capture exactly what users see
4. Results displayed in grid for comparison

## Docker vs Native

| Mode | Browsers | Use Case |
|------|----------|----------|
| Docker | Chromium, Firefox | Quick setup, consistent environment |
| Native | Chrome, Firefox, Edge | Full browser comparison on Windows |
