import json
import hashlib
import time

# -------- Authorized Nodes --------
AUTHORIZED_NODES = ["AIIMS", "IITB", "IITD", "IITK", "IITM", "IITKGP", "IITR", "IITG", "IITBH", "IISc", "IISER", "NITK", "NITR", "NITW", "NITD", "NITJ", "NITC", "NITP", "NITM", "NITG", "BITS", "IIIT-H", "IIIT-B", "IIIT-D", "IIIT-NR", "ISI", "TIFR", "JNU", "DU", "AMU", "BHU", "PU", "AU", "CU", "MU", "GU", "RU", "SU", "TU", "VIT", "SRM", "MIT", "SNU", "Ashoka", "OPJGU", "JGU", "IGNOU", "IIM-A", "IIM-B", "IIIM-C", "IIM-L"]

# -------- Blockchain Class --------
class Blockchain:
    def __init__(self):
        self.chain = []
        self.add_genesis()
    
    def add_genesis(self):
        genesis = {
            "index": 0,
            "timestamp": time.time(),
            "student_id": "NA",
            "course": "NA",
            "credits": 0,
            "prev_hash": "0",
            "creator": "system"
        }
        genesis["hash"] = self.hash_block(genesis)
        self.chain.append(genesis)
    
    def hash_block(self, block):
        block_str = json.dumps(block, sort_keys=True).encode()
        return hashlib.sha256(block_str).hexdigest()
    
    def add_block(self, student_id, course, credits, creator):
        if creator not in AUTHORIZED_NODES:
            return None, f"Block rejected: {creator} not authorized!"
        
        block = {
            "index": len(self.chain),
            "timestamp": time.time(),
            "student_id": student_id,
            "course": course,
            "credits": credits,
            "prev_hash": self.chain[-1]["hash"],
            "creator": creator
        }
        block["hash"] = self.hash_block(block)
        self.chain.append(block)
        return block, f"Block {block['index']} added for Student {student_id} by {creator}."
    
    def get_student_records(self, student_id):
        return [block for block in self.chain if block["student_id"] == student_id]

# Initialize blockchain (persists between Lambda invocations)
blockchain = Blockchain()

def lambda_handler(event, context):
    print("Received event:", json.dumps(event))
    
    # Handle CORS preflight
    if event.get('httpMethod') == 'OPTIONS':
        return {
            'statusCode': 200,
            'headers': {
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
                'Access-Control-Allow-Headers': 'Content-Type'
            },
            'body': ''
        }
    
    # Parse request
    http_method = event.get('httpMethod', 'POST')
    body = event.get('body', '{}')
    
    try:
        if body:
            request_data = json.loads(body)
        else:
            request_data = {}
    except:
        request_data = {}
    
    # Determine operation from path or body
    path = event.get('path', '')
    operation = request_data.get('operation', '')
    
    # Route the request
    try:
        if path == '/chain' or operation == 'getChain':
            # Get blockchain
            response_body = {
                'chain': blockchain.chain,
                'length': len(blockchain.chain),
                'message': 'Blockchain retrieved successfully'
            }
        
        elif path == '/add_block' or operation == 'addCredit':
            # Add new block
            student_id = request_data.get('studentId') or request_data.get('student_id')
            course = request_data.get('course')
            credits = request_data.get('credits')
            creator = request_data.get('creator') or request_data.get('university')
            
            if not all([student_id, course, credits, creator]):
                return {
                    'statusCode': 400,
                    'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
                    'body': json.dumps({'error': 'Missing required fields'})
                }
            
            block, message = blockchain.add_block(student_id, course, credits, creator)
            
            if block:
                response_body = {
                    'success': True,
                    'message': message,
                    'block': block,
                    'chainLength': len(blockchain.chain)
                }
            else:
                response_body = {
                    'success': False,
                    'message': message,
                    'error': 'Unauthorized creator'
                }
        
        elif path == '/nodes' or operation == 'getNodes':
            # Get authorized nodes
            response_body = {
                'nodes': AUTHORIZED_NODES,
                'count': len(AUTHORIZED_NODES)
            }
        
        elif path.startswith('/search/') or operation == 'getStudentCredits':
            # Search student
            if path.startswith('/search/'):
                student_id = path.split('/search/')[1]
            else:
                student_id = request_data.get('studentId') or request_data.get('student_id')
            
            records = blockchain.get_student_records(student_id)
            total_credits = sum(record.get('credits', 0) for record in records)
            
            response_body = {
                'studentId': student_id,
                'records': records,
                'totalCredits': total_credits,
                'count': len(records)
            }
        
        elif path == '/add_node' or operation == 'addNode':
            # Add new node
            node = request_data.get('node') or request_data.get('name')
            if node and node not in AUTHORIZED_NODES:
                AUTHORIZED_NODES.append(node)
                response_body = {
                    'success': True,
                    'message': f'Node {node} added successfully',
                    'nodes': AUTHORIZED_NODES
                }
            else:
                response_body = {
                    'success': False,
                    'message': f'Node {node} already exists or invalid',
                    'nodes': AUTHORIZED_NODES
                }
        
        else:
            # Default response
            response_body = {
                'message': 'Academic Blockchain API',
                'availableOperations': [
                    'addCredit (POST)',
                    'getChain (GET)',
                    'getStudentCredits (GET)',
                    'getNodes (GET)',
                    'addNode (POST)'
                ],
                'endpoints': {
                    'GET /chain': 'Get full blockchain',
                    'POST /add_block': 'Add new block',
                    'GET /nodes': 'Get authorized nodes',
                    'GET /search/{student_id}': 'Get student records',
                    'POST /add_node': 'Add new node'
                }
            }
        
        # Return successful response
        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps(response_body)
        }
    
    except Exception as e:
        print("Error:", str(e))
        return {
            'statusCode': 500,
            'headers': {'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*'},
            'body': json.dumps({'error': str(e), 'message': 'Internal server error'})
        }