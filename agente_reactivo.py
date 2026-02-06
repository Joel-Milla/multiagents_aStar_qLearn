import mesa
from mesa import Agent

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
        self.width = self.model.grid.width
        self.height = self.model.grid.height
        self.route = []
        self.start = pos

    # Move Function
    def move(self):
        x,y = self.pos
        movements = [(1, 0), (-1,0), (0, 1), (0, -1)] # arriba,abajo,izquierda,derecha
        for movement in movements:
            dx,dy = movement
            nx, ny = dx + x, dy + y
            next_pos = (nx, ny)
            
            if not self.within_bounds(next_pos):
                continue
            if self.is_obstacle(next_pos):
                continue

            self.model.grid.move_agent(self, next_pos)
            # add the movement to the json
            json_move = {"x":nx,"y":ny}
            self.model.json_data["moves"].append(json_move)  #  appends the move to the json
            break  

    
    def step(self):
        self.move()
    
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

def obtainReactivePath(initialGrid):
    model = SpaceModel(11, 11, initialGrid)
    for _ in range(15):
        model.step()
        
    return model.json_data