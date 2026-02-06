import mesa
from mesa import Agent
import heapq

class Node:
    def __init__(self, x, y):
        self.key = f"{x}_{y}"
        self.x = x
        self.y = y
        self.parent = None
        self.g = 0  # Actual cost from start
        self.h = 0  # Heuristic to goal
        self.totalCost = 0
    

# Agente obstaculo
class ObstacleAgent(Agent):
    def __init__(self, unique_id, model):
        super().__init__(unique_id, model)
    
    def step(self):
        pass
    
# Agente Walle
class WalleAgent(Agent):
    """Se crea el agente walle, junto con su posicion y funcion para moverse."""

    # se recibe el modelo donde existe el agente, y la celda inicial
    def __init__(self, unique_id, model, pos, goal):
        super().__init__(unique_id, model)
        self.goal = goal
        self.next_cost = 1
        self.curr_cost = 0
        self.width = self.model.grid.width
        self.height = self.model.grid.height
        self.route = []
        self.start = pos
        self.calculate_AStar()
    
    def calculate_AStar(self):
        movements = [(1, 0), (-1,0), (0, 1), (0, -1)] # arriba,abajo,izquierda,derecha
        
        orderedQ = []
        openDict = {} # quick look up
        closedDict = {}
        
        x,y = self.start
        cost = self.cost((x,y))
        openDict[self.get_key(x,y)] = cost
        node = Node(x,y)
        heapq.heappush(orderedQ, (cost, node.key, node))
        
        x_goal, y_goal = self.goal
        while(self.get_key(x_goal, y_goal) not in closedDict):
            cost, _, node = heapq.heappop(orderedQ) # get lowest element
            
            # Se calcula los posibles movimientos que tienen el mismo costo
            for movement in movements:
                # calcualte child       
                dx, dy = movement
                nx, ny = dx + node.x, dy + node.y
                possible_move = (nx, ny)
                
                new_node = Node(nx, ny)
                new_node.parent = node
                # se checa que si esta dentro del grid y no es obstaculo
                if (not self.within_bounds(possible_move)):
                    continue
                
                if (self.is_obstacle(possible_move)):
                    continue
                # if has already traversed the node, continue
                if self.get_key(nx,ny) in closedDict:
                    continue
                new_node.g = node.g + 1  # ← Parent's g + 1 step
                new_node.h = self.cost(possible_move)
                new_cost = new_node.g + new_node.h
                new_node.totalCost = new_cost
                
                # add the node to process
                if new_node.key not in openDict or new_cost < openDict[new_node.key]:
                    
                    heapq.heappush(orderedQ, (new_cost, new_node.key, new_node))
                    openDict[new_node.key] = new_cost

            # remove the node from the open list and add it to the closed list
            closedDict[node.key] = node
            if node.key in openDict:
                del openDict[node.key]
            
        # save the route to follow
        curr_node = closedDict[self.get_key(x_goal, y_goal)]
        
        # save everything until there is no parent (when reaching start)
        while (curr_node.parent is not None):
            pos = (curr_node.x, curr_node.y)
            self.route.append(pos)
            curr_node = curr_node.parent
        
    def get_key(self, x, y):
        return f"{x}_{y}"

    # Move Function
    def move(self):
        move = self.route[-1]
        
        # se actualiza la posicion del agente
        self.model.grid.move_agent(self, move)
        self.pos = move
        x,y = move
        json_move = {"x":x,"y":y}
        
        self.model.json_data["moves"].append(json_move)  #  appends the move to the json
        self.route.pop()
 
    
    def step(self):
        self.move()
    
    # calculates the cost of being in one position
    def cost(self, pos):
        # euclidean cost (heuristic)
        x_pos, y_pos = pos
        x_goal, y_goal = self.goal
        diff_x = (x_pos - x_goal)
        diff_y = (y_pos - y_goal)
        
        return diff_x*diff_x + diff_y*diff_y
    
     # calculates if x,y are within bounds of the grid
    def within_bounds(self, pos):
        x, y = pos
        return 0 <= x < self.width and 0 <= y < self.height
    
    # calculates if there is an obstacle in certain position
    def is_obstacle(self, pos):
        cell_contents = self.model.grid.get_cell_list_contents([pos])
        for agent in cell_contents:
            if isinstance(agent, ObstacleAgent):
                return True
        return False
        

class SpaceModel(mesa.Model):
    """Modelo con un numero de agentes. Ademas, se crea una cuadricula donde interactuan los agentes"""

    def __init__(self, width, height, initialGrid, seed=None):
        super().__init__(seed=seed)
    
        # cuadricula: Espacio de Moore
        self.grid = mesa.space.MultiGrid(width, height, torus=True)
        self.schedule = mesa.time.RandomActivation(self) # Schedule decide que agentes y en que orden se llaman las funciones step
        
        # get data from json from unity
        start, goal, obstacles = self.get_json_data(initialGrid)
        for indx, pos_obs in enumerate(obstacles):
            agent_obs = ObstacleAgent(f"Obstacle_{indx}", self)
            self.grid.place_agent(agent_obs, pos_obs)
            # no se agrega al schedule porque no queremos que cada step() llame al step() del obstaculo
        
        # se crea en posicion 0,0 y la meta es 10,10
        self.goal = goal
        agent = WalleAgent(0, self, start, self.goal)
        self.schedule.add(agent)
        self.grid.place_agent(agent, start)
        
        self.num_agents = 1
        self.num_obstacles = len(obstacles)
        self.reached_goal = False
        self.visualize()
        
        self.json_data = {
            "moves": [],
        }
    
    def get_json_data(self, initialGrid):
        # Access the data
        obstacles_xy = initialGrid["obstacles"]           # List of {x, y} dicts
        start_xy = initialGrid["startCoord"]              # {x, y}
        goal_xy = initialGrid["goalCoord"]                # {x, y}

        # Get obstacles as list of tuples
        obstacles = [(obs["x"], obs["y"]) for obs in obstacles_xy]
        # Output: [(0, 8), (1, 8), (3, 8), (4, 8), (8, 3), (8, 4), (8, 5)]
        
        start = (start_xy["x"], start_xy["y"])
        goal = (goal_xy["x"], goal_xy["y"])

        return (start, goal, obstacles)
    
    def step(self):
        self.schedule.step()  # This calls step() on each agent
        self.visualize()
        
    def visualize(self):
        '''
        Se le pidio a claude ayuda para visualizar cada movimiento
        '''
        # se crea el grid vacio
        grid_display = [['•' for _ in range(self.grid.width)] for _ in range(self.grid.height)]
        
        # Marcar obstáculos
        for cell_content, (x, y) in self.grid.coord_iter():
            for agent in cell_content:
                if isinstance(agent, ObstacleAgent):
                    grid_display[y][x] = '■'
                elif isinstance(agent, WalleAgent):
                    grid_display[y][x] = 'A'
                    if ((x,y) == self.goal):
                        self.reached_goal = True

        x,y = self.goal
        if not (self.reached_goal):
            grid_display[y][x] = 'G'
        
        # Se flipea en y para que 0,0 sea en la esquina inferior izquierda
        print()
        for row in reversed(grid_display):
            print(' '.join(row))
        
        if (self.reached_goal):
            print("Goal Reached!")

def obtainAStarPath(initialGrid):
    model = SpaceModel(11, 11, initialGrid)
    while (not model.reached_goal):
        model.step()
        
    return model.json_data