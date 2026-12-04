# Import
from flask import Flask, render_template,request, redirect



app = Flask(__name__)

# Página de contenidos en ejecución
@app.route('/')
def index():
    return render_template('index.html')


# Habilidades dinámicas
@app.route('/', methods=['POST'])
def process_form():
    button_python = request.form.get('button_python')
    form_login = request.form['email']
    form_password = request.form['text']
    

    with open('mensajes.txt', 'a', encoding='utf-8') as f:
            f.write(f"Email: {form_login}\nMensaje: {form_password}\n---\n")

    return render_template('index.html', button_python=button_python, form_login=form_login, form_password=form_password)


if __name__ == "__main__":
    app.run(debug=True)
