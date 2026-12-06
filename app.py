import hmac
# Import Flask modules
from flask import Flask, abort, request, render_template, g
from flaskext.mysql import MySQL
import os

# Create an object named app
app = Flask(__name__)


@app.before_request
def authorize_changes():
    if request.method == 'POST' and request.endpoint in {'add_record', 'update_record', 'delete_record'}:
        expected = os.getenv('PHONEBOOK_WRITE_TOKEN', '')
        supplied = request.form.get('write_token', '')
        if not expected or not hmac.compare_digest(supplied.encode(), expected.encode()):
            abort(403)


# This "/home/ec2-user/dbserver.endpoint" file has to be created from cloudformation template and it has RDS endpoint
db_endpoint = open(os.getenv('DB_ENDPOINT_FILE', '/home/ec2-user/dbserver.endpoint'), 'r', encoding='UTF-8')

# Configure mysql database

app.config['MYSQL_DATABASE_HOST'] = db_endpoint.readline().strip()
app.config['MYSQL_DATABASE_USER'] = 'admin'
app.config['MYSQL_DATABASE_PASSWORD'] = os.environ['DB_PASSWORD']
app.config['MYSQL_DATABASE_DB'] = 'clarusway_phonebook'
app.config['MYSQL_DATABASE_PORT'] = 3306
db_endpoint.close()
mysql = MySQL()
mysql.init_app(app) 
def get_cursor():
    if 'connection' not in g:
        g.connection = mysql.connect()
        g.connection.autocommit(True)
        g.cursor = g.connection.cursor()
    return g.cursor


@app.teardown_appcontext
def close_connection(error=None):
    cursor = g.pop('cursor', None)
    if cursor is not None:
        cursor.close()
    connection = g.pop('connection', None)
    if connection is not None:
        connection.close()

# Write a function named `init_todo_db` create phonebook table within clarusway_phonebook db, if it doesn't exist

def init_phonebook_db():
    cursor = get_cursor()
    phonebook_table = """
    CREATE TABLE IF NOT EXISTS clarusway_phonebook.phonebook(
    id INT NOT NULL AUTO_INCREMENT,
    name VARCHAR(100) NOT NULL,
    number VARCHAR(100) NOT NULL,
    PRIMARY KEY (id)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
    """
    cursor.execute(phonebook_table) # This is the connection to our database.

# Write a function named `find_persons` which finds persons' record using the keyword from the phonebook table in the db,and returns result as list of dictionary 
# `[{'id': 1, 'name':'XXXX', 'number': 'XXXXXX'}]`.

# This function is to find my results that has "keyword" into database
def find_persons(keyword):
    cursor = get_cursor()
    cursor.execute("SELECT * FROM phonebook WHERE name LIKE %s", ("%" + keyword.strip().lower() + "%",))
    result = cursor.fetchall() 
    persons =[{'id':row[0], 'name':row[1].strip().title(), 'number':row[2]} for row in result] 
    if len(persons) == 0: 
        persons = [{'name':'No Result', 'number':'No Result'}] 
    return persons


# Write a function named `insert_person` which inserts person into the phonebook table in the db,
# and returns text info about result of the operation

def insert_person(name, number):
    cursor = get_cursor()
    cursor.execute("SELECT * FROM phonebook WHERE name = %s", (name.strip().lower(),))
    row = cursor.fetchone()
    if row is not None: 
        return f'Person with name {row[1].title()} already exits.'
    cursor.execute("INSERT INTO phonebook (name, number) VALUES (%s, %s)", (name.strip().lower(), number))
    return f'Person {name.strip().title()} added to Phonebook successfully' # person given by user added to phonebook 

# Write a function named `update_person` which updates the person's record in the phonebook table,
# and returns text info about result of the operation
def update_person(name, number):
    cursor = get_cursor()
    cursor.execute("SELECT * FROM phonebook WHERE name = %s", (name.strip().lower(),))
    row = cursor.fetchone()
    if row is None: 
        return f'Person with name {name.strip().title()} does not exist.'
    cursor.execute("UPDATE phonebook SET number = %s WHERE id = %s", (number, row[0]))

    return f'Phone record of {name.strip().title()} is updated successfully'


# Write a function named `delete_person` which deletes person record from the phonebook table in the db,
# and returns returns text info about result of the operation
def delete_person(name):
    cursor = get_cursor()
    cursor.execute("SELECT * FROM phonebook WHERE name = %s", (name.strip().lower(),))
    row = cursor.fetchone()
    if row is None:
        return f'Person with name {name.strip().title()} does not exist, no need to delete.'
    cursor.execute("DELETE FROM phonebook WHERE id = %s", (row[0],))
    return f'Phone record of {name.strip().title()} is deleted from the phonebook successfully'

# Write a function named `find_records` which finds phone records by keyword using `GET` and `POST` methods,
# using template files named `index.html` given under `templates` folder
# and assign to the static route of ('/')
@app.route('/', methods=['GET', 'POST'])
def find_records():
    if request.method == 'POST':
        keyword = request.form['username']
        persons_app = find_persons(keyword) 
        return render_template('index.html', persons_html=persons_app, keyword=keyword, show_result=True, developer_name='Yazen Albu')
    else:
        return render_template('index.html', show_result=False, developer_name='Yazen Albu')


# Write a function named `add_record` which inserts new record to the database using `GET` and `POST` methods,
# using template files named `add-update.html` given under `templates` folder
# and assign to the static route of ('add')
@app.route('/add', methods=['GET', 'POST'])
def add_record():
    if request.method == 'POST':
        name = request.form['username']
        if name is None or name.strip() == "":
            return render_template('add-update.html', not_valid=True, message='Invalid input: Name can not be empty', show_result=False, action_name='save', developer_name='Yazen Albu')
        elif name.isdecimal(): 
            return render_template('add-update.html', not_valid=True, message='Invalid input: Name of person should be text', show_result=False, action_name='save', developer_name='Yazen Albu')
        phone_number = request.form['phonenumber']
        if phone_number is None or phone_number.strip() == "": 
            return render_template('add-update.html', not_valid=True, message='Invalid input: Phone number can not be empty', show_result=False, action_name='save', developer_name='Yazen Albu')
        elif not phone_number.isdecimal(): 
            return render_template('add-update.html', not_valid=True, message='Invalid input: Phone number should be in numeric format', show_result=False, action_name='save', developer_name='Yazen Albu')
        result_app = insert_person(name, phone_number)
        return render_template('add-update.html', show_result=True, result_html=result_app, not_valid=False, action_name='save', developer_name='Yazen Albu') 
    else:
        return render_template('add-update.html', show_result=False, not_valid=False, action_name='save', developer_name='Yazen Albu')

# Write a function named `update_record` which updates the record in the db using `GET` and `POST` methods,
# using template files named `add-update.html` given under `templates` folder
# and assign to the static route of ('update')
@app.route('/update', methods=['GET', 'POST'])
def update_record():
    if request.method == 'POST':
        name = request.form['username']
        if name is None or name.strip() == "":
            return render_template('add-update.html', not_valid=True, message='Invalid input: Name can not be empty', show_result=False, action_name='update', developer_name='Yazen Albu')
        phone_number = request.form['phonenumber']
        if phone_number is None or phone_number.strip() == "":
            return render_template('add-update.html', not_valid=True, message='Invalid input: Phone number can not be empty', show_result=False, action_name='update', developer_name='Yazen Albu')
        elif not phone_number.isdecimal():
            return render_template('add-update.html', not_valid=True, message='Invalid input: Phone number should be in numeric format', show_result=False, action_name='update', developer_name='Yazen Albu')

        result_app = update_person(name, phone_number) 
        return render_template('add-update.html', show_result=True, result_html=result_app, not_valid=False, action_name='update', developer_name='Yazen Albu') 
    else:
        return render_template('add-update.html', show_result=False, not_valid=False, action_name='update', developer_name='Yazen Albu')

# Write a function named `delete_record` which updates the record in the db using `GET` and `POST` methods,
# using template files named `delete.html` given under `templates` folder
# and assign to the static route of ('delete')
@app.route('/delete', methods=['GET', 'POST'])
def delete_record():
    if request.method == 'POST':
        name = request.form['username']
        if name is None or name.strip() == "":
            return render_template('delete.html', not_valid=True, message='Invalid input: Name can not be empty', show_result=False, developer_name='Yazen Albu')
        result_app = delete_person(name)
        return render_template('delete.html', show_result=True, result_html=result_app, not_valid=False, developer_name='Yazen Albu') 
    else:
        return render_template('delete.html', show_result=False, not_valid=False, developer_name='Yazen Albu')


# Add a statement to run the Flask application which can be reached from any host on port 80.
if __name__== '__main__':
    with app.app_context():
        init_phonebook_db()
    # app.run(debug=True)
    app.run(host='0.0.0.0', port=80) 
