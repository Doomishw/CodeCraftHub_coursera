from datetime import datetime
import json
import os

from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__)
# Permite peticiones desde el navegador (necesario para la Parte 2 con Bolt)
CORS(app)

# Garantiza que courses.json siempre viva junto a app.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, 'courses.json')

VALID_STATUSES = ['Not Started', 'In Progress', 'Completed']
REQUIRED_FIELDS = ['name', 'description', 'target_date', 'status']


def load_courses():
    """Carga los cursos desde courses.json y crea el archivo si no existe."""
    if not os.path.exists(DATA_FILE):
        save_courses([])
        return []

    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def save_courses(courses):
    """Guarda la lista de cursos en courses.json. Retorna True si tuvo éxito."""
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump(courses, f, indent=2, ensure_ascii=False)
        return True
    except OSError:
        return False


def get_next_id(courses):
    """Devuelve el siguiente ID incremental disponible."""
    return max((course['id'] for course in courses), default=0) + 1


def is_valid_date(date_str):
    """Valida que la fecha tenga formato estricto YYYY-MM-DD."""
    if not isinstance(date_str, str) or len(date_str) != 10:
        return False
    try:
        datetime.strptime(date_str, '%Y-%m-%d')
        return True
    except ValueError:
        return False


@app.route('/', methods=['GET'])
def home():
    """Comprobación rápida de que el servidor está en ejecución."""
    return jsonify({
        'success': True,
        'message': 'CodeCraftHub API is running',
        'base_endpoint': '/api/courses'
    }), 200


@app.route('/api/courses/stats', methods=['GET'])
def get_stats():
    """(Opcional) Total de cursos y conteo por estado."""
    courses = load_courses()
    counts = {status: 0 for status in VALID_STATUSES}
    for course in courses:
        status = course.get('status')
        if status in counts:
            counts[status] += 1

    return jsonify({
        'success': True,
        'stats': {
            'total': len(courses),
            'by_status': counts
        }
    }), 200


@app.route('/api/courses/search', methods=['GET'])
def search_courses():
    """(Opcional) Busca cursos por texto en nombre o descripción."""
    query = request.args.get('q', '').strip().lower()
    if not query:
        return jsonify({
            'success': False,
            'error': 'Query parameter "q" is required'
        }), 400

    courses = load_courses()
    matches = [
        c for c in courses
        if query in c.get('name', '').lower()
        or query in c.get('description', '').lower()
    ]
    return jsonify({
        'success': True,
        'count': len(matches),
        'courses': matches
    }), 200


@app.route('/api/courses', methods=['GET'])
def get_all_courses():
    """Obtiene todos los cursos."""
    courses = load_courses()
    return jsonify({
        'success': True,
        'count': len(courses),
        'courses': courses
    }), 200


@app.route('/api/courses/<int:course_id>', methods=['GET'])
def get_course(course_id):
    """Obtiene un curso específico por su ID."""
    courses = load_courses()
    course = next((c for c in courses if c['id'] == course_id), None)

    if not course:
        return jsonify({'success': False, 'error': 'Course not found'}), 404

    return jsonify({'success': True, 'course': course}), 200


@app.route('/api/courses', methods=['POST'])
def add_course():
    """Crea un nuevo curso."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({
            'success': False,
            'error': 'Invalid or missing JSON body'
        }), 400

    for field in REQUIRED_FIELDS:
        value = data.get(field)
        if value is None or (isinstance(value, str) and not value.strip()):
            return jsonify({
                'success': False,
                'error': f'Missing required field: {field}'
            }), 400
        if not isinstance(value, str):
            return jsonify({
                'success': False,
                'error': f'Field "{field}" must be a string'
            }), 400

    target_date = data['target_date'].strip()
    if not is_valid_date(target_date):
        return jsonify({
            'success': False,
            'error': 'Invalid target_date format. Use YYYY-MM-DD'
        }), 400

    status = data['status'].strip()
    if status not in VALID_STATUSES:
        return jsonify({
            'success': False,
            'error': f'Status must be one of: {", ".join(VALID_STATUSES)}'
        }), 400

    courses = load_courses()
    new_course = {
        'id': get_next_id(courses),
        'name': data['name'].strip(),
        'description': data['description'].strip(),
        'target_date': target_date,
        'status': status,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

    courses.append(new_course)
    if not save_courses(courses):
        return jsonify({
            'success': False,
            'error': 'Failed to save course to file'
        }), 500

    return jsonify({
        'success': True,
        'message': 'Course added successfully',
        'course': new_course
    }), 201


@app.route('/api/courses/<int:course_id>', methods=['PUT'])
def update_course(course_id):
    """Actualiza uno o más campos de un curso existente."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return jsonify({
            'success': False,
            'error': 'Invalid or empty JSON body'
        }), 400

    if not any(field in data for field in REQUIRED_FIELDS):
        return jsonify({
            'success': False,
            'error': 'No valid fields provided for update'
        }), 400

    courses = load_courses()
    course = next((c for c in courses if c['id'] == course_id), None)
    if not course:
        return jsonify({'success': False, 'error': 'Course not found'}), 404

    if 'name' in data:
        if not isinstance(data['name'], str) or not data['name'].strip():
            return jsonify({'success': False, 'error': 'Field "name" must be a non-empty string'}), 400
        course['name'] = data['name'].strip()

    if 'description' in data:
        if not isinstance(data['description'], str) or not data['description'].strip():
            return jsonify({'success': False, 'error': 'Field "description" must be a non-empty string'}), 400
        course['description'] = data['description'].strip()

    if 'target_date' in data:
        if not isinstance(data['target_date'], str) or not is_valid_date(data['target_date'].strip()):
            return jsonify({'success': False, 'error': 'Invalid target_date format. Use YYYY-MM-DD'}), 400
        course['target_date'] = data['target_date'].strip()

    if 'status' in data:
        if not isinstance(data['status'], str) or data['status'].strip() not in VALID_STATUSES:
            return jsonify({
                'success': False,
                'error': f'Status must be one of: {", ".join(VALID_STATUSES)}'
            }), 400
        course['status'] = data['status'].strip()

    if not save_courses(courses):
        return jsonify({
            'success': False,
            'error': 'Failed to save changes to file'
        }), 500

    return jsonify({
        'success': True,
        'message': 'Course updated successfully',
        'course': course
    }), 200


@app.route('/api/courses/<int:course_id>', methods=['DELETE'])
def delete_course(course_id):
    """Elimina un curso por su ID."""
    courses = load_courses()
    course_index = next((i for i, c in enumerate(courses) if c['id'] == course_id), None)

    if course_index is None:
        return jsonify({'success': False, 'error': 'Course not found'}), 404

    deleted_course = courses.pop(course_index)
    if not save_courses(courses):
        return jsonify({
            'success': False,
            'error': 'Failed to delete course from file'
        }), 500

    return jsonify({
        'success': True,
        'message': 'Course deleted successfully',
        'deleted_course': deleted_course
    }), 200


if __name__ == '__main__':
    print('CodeCraftHub API is starting...')
    print(f'Data will be stored in: {DATA_FILE}')
    print('API will be available at: http://localhost:5000')
    app.run(debug=True, host='0.0.0.0', port=5000)