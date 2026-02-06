import mesa
from mesa import Agent
import numpy as np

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
        
        self.alpha = 0.1
        self.gamma = 0.9
        self.r = 1
        self.epsilon = 0.1
        self.iteraciones = 1000
        self.initial_vals = 100
        self.acciones = [(-1, 0), (1, 0), (0, -1), (0, 1)] # Acciones: [arriba, abajo, izquierda, derecha]
        self.Q = np.zeros((self.width, self.height, 4))
        self.route = []
        self.calculate_qTable()
    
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

    # Se corre un episodio de la QTable
    def episodio(self):
        x, y = self.start
        
        max_steps = 100  # Prevent infinite loops
        for _ in range(max_steps):
            # Epsilon-greedy - intenta varias opciones para llegar a la meta
            if np.random.random() < self.epsilon:
                a = np.random.randint(4)
            else:
                valores = self.Q[x, y]
                max_valor = np.max(valores)
                indices_max = np.where(valores == max_valor)[0]
                a = np.random.choice(indices_max)
            
            dx,dy = self.acciones[a]
            nx,ny = x + dx, y + dy
            
            if not self.within_bounds((nx, ny)) or self.is_obstacle((nx, ny)):
                # Movimiento invalido
                reward = -10
                nx, ny = x, y  # se queda
            elif (nx, ny) == self.goal:
                reward = 100  # gran recompensa
            else:
                reward = -1  # recompensa pequena

            max_next_Q = np.max(self.Q[nx, ny])
            self.Q[x, y, a] = self.Q[x, y, a] + self.alpha * (reward + self.gamma * max_next_Q - self.Q[x, y, a])
            
            x, y = nx, ny
            if (x, y) == self.goal:
                break
    
    # Se inicializa la qTable con zeros y los obstaculos con -(initial_vals)
    def initialize_qTable(self):        
        # Inicializar valores especiales
        for x in range(self.width):
            for y in range(self.height):
                for a in range(len(self.acciones)):
                    dx, dy = self.acciones[a]
                    nx, ny = x + dx, y + dy
                    
                    # Fuera del grid
                    if not self.within_bounds((nx,ny)):
                        self.Q[x, y, a] = -1*self.initial_vals
                    # Llega a obstáculo
                    elif self.is_obstacle((nx, ny)):
                        self.Q[x, y, a] = -1*self.initial_vals
                    # Llega a la meta
                    elif (nx, ny) == self.goal:
                        self.Q[x, y, a] = self.initial_vals

    # Set the array that the agent will follow
    def set_route(self):
        x, y = self.start
        
        while (x, y) != self.goal:
            # Elegir la mejor acción
            a = np.argmax(self.Q[x, y])
            dx, dy = self.acciones[a]
            nx, ny = x + dx, y + dy
            
            # Verificar que sea válido
            if not self.within_bounds((nx,ny)) or self.is_obstacle((nx, ny)):
                print(f"Error: camino bloqueado en ({x},{y})")
                break
            
            x, y = nx, ny
            self.route.append((x, y))
            
    def calculate_qTable(self):
        self.initialize_qTable()
        for _ in range(self.iteraciones):
            self.episodio()
        
        # Set the array that the agent will follow
        self.set_route()

    # Move Function
    def move(self):
        move = self.route[0]
        
        # se actualiza la posicion del agente
        self.model.grid.move_agent(self, move)
        self.pos = move
        x,y = move
        json_move = {"x":x,"y":y}
        
        self.model.json_data["moves"].append(json_move)  #  appends the move to the json
        self.route.pop(0)
    
    def step(self):
        self.move()
      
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
        
        # se crea en posicion start y la meta es goal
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

def obtainQLearningPath(initialGrid):
    model = SpaceModel(11, 11, initialGrid)
    while (not model.reached_goal):
        model.step()
        
    return model.json_data