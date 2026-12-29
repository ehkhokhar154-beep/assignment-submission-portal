import json
import os
import re
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

URL_REGEX = re.compile(
    r'^(?:http|ftp)s?://'
    r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+(?:[A-Z]{2,6}\.?|[A-Z0-9-]{2,}\.?)|'
    r'localhost|'
    r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'
    r'(?::\d+)?'
    r'(?:/?|[/?]\S+)$', re.IGNORECASE)


def get_data_dir():
    """Return the configured data directory and ensure it exists."""
    data_dir = os.environ.get('DATA_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data'))
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


def get_submissions_file():
    """Return the path to the JSON file storing submissions."""
    return os.path.join(get_data_dir(), 'submissions.json')


def load_submissions():
    """Load saved submissions from disk."""
    filepath = get_submissions_file()
    if not os.path.exists(filepath):
        return []
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_submissions(submissions):
    """Persist submissions atomically to disk."""
    filepath = get_submissions_file()
    tmp_path = f"{filepath}.tmp"
    with open(tmp_path, 'w', encoding='utf-8') as f:
        json.dump(submissions, f, indent=2)
    os.replace(tmp_path, filepath)


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint for container orchestration."""
    return jsonify({'status': 'ok'}), 200


@app.route('/', methods=['GET', 'POST'])
def index():
    error = None
    submissions = load_submissions()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        reg_num = request.form.get('reg_num', '').strip()
        title = request.form.get('title', '').strip()
        url = request.form.get('url', '').strip()

        if not name or not reg_num or not title or not url:
            error = "All fields are required, including Registration Number."
        elif not URL_REGEX.match(url):
            error = "Bad URL."  # Intentional defect for CI failure demo
        else:
            submissions.append({
                'name': name,
                'reg_num': reg_num,
                'title': title,
                'url': url
            })
            save_submissions(submissions)

    return render_template('index.html', submissions=submissions, error=error)


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)