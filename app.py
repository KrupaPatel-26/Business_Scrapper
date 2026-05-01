from flask import Flask, render_template, request, redirect, url_for, send_from_directory
import os
import subprocess

app = Flask(__name__)
OUTPUT_DIR = "output"

@app.route("/")
def index():
    """Render the homepage to enter search details."""
    return render_template("index.html")


@app.route("/scrape", methods=["POST"])
def scrape():
    """Handle the search request and run the scraper."""
    search_term = request.form.get("search_term")
    total_searches = request.form.get("total_searches")

    if not search_term or not total_searches.isdigit():
        return "Invalid input. Please enter valid search term and number.", 400

    # Run the scraper script with provided inputs
    command = ["python", "scrapper.py", "-s", search_term, "-t", total_searches]
    subprocess.run(command)

    return redirect(url_for("view_files"))


@app.route("/files")
def view_files():
    """Display the list of output files."""
    files = os.listdir(OUTPUT_DIR) if os.path.exists(OUTPUT_DIR) else []
    return render_template("files.html", files=files)


@app.route("/download/<filename>")
def download_file(filename):
    """Allow file download."""
    return send_from_directory(OUTPUT_DIR, filename, as_attachment=True)


if __name__ == "__main__":
    app.run(debug=True, port=5005)  # Change port to 5001 or another available port
    
