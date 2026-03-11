from flask import Flask, jsonify

app = Flask(__name__)

@app.route('/test')
def test():
    return "Test works!"

@app.route('/debug')
def debug():
    return jsonify({'status': 'working'})

if __name__ == '__main__':
    print("\n" + "="*50)
    print("DEBUG TEST SERVER")
    print("="*50)
    print("Try: http://127.0.0.1:5000/test")
    print("Try: http://127.0.0.1:5000/debug")
    print("="*50 + "\n")
    app.run(debug=True, port=5000)