from fastapi import FastAPI, Path, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import Field, BaseModel, computed_field
from typing import Annotated, Literal, Optional
import json

app = FastAPI()


##---------------------------------------Pydantic Model-----------------------------------------------------------------------------

class car_rule(BaseModel):
    id: Annotated[str, Field(..., description='Id Of The Car', examples=['C001'])]
    owner_name: Annotated[str, Field(..., description='Owner name', max_length=50)]
    city: Annotated[str, Field(..., max_length=20)]
    car_brand: Annotated[str, Field(..., max_length=30)]
    car_model: Annotated[str, Field(..., max_length=30)]
    service_type: Annotated[Literal['Basic', 'Premium', 'Full'], Field(...)]
    kilometers_driven: Annotated[float, Field(..., gt=0)]
    service_charge: Annotated[float, Field(..., gt=0)]



    ## calculate total service cost
    @computed_field
    @property
    def total_cost(self) -> float:
        total = round(self.kilometers_driven * self.service_charge, 2)
        return total

    ## calculate service verdict
    @computed_field
    @property
    def service_status(self) -> str:
        if self.total_cost < 5000:
            return 'Normal Service'
        elif self.total_cost < 15000:
            return 'Medium Service'
        else:
            return 'Heavy Service'

##-----------------------------------------------------------------------------------------------------------------------------



##---------------------------------------Pydantic Model (Update)-----------------------------------------------------------------------------

class car_update_rule(BaseModel):
    owner_name: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    car_brand: Annotated[Optional[str], Field(default=None)]
    car_model: Annotated[Optional[str], Field(default=None)]
    service_type: Annotated[Optional[Literal['Basic', 'Premium', 'Full']], Field(default=None)]
    kilometers_driven: Annotated[Optional[float], Field(default=None)]
    service_charge: Annotated[Optional[float], Field(default=None)]


##---------------------------------------Load Data From Json File---------------------------------------------------------------

def load_data():
    with open('cars.json', 'r') as f:
        data = json.load(f)

    return data

##-----------------------------------------------------------------------------------------------------------------------------


##---------------------------------------Save Data---------------------------------------------------------------

def save_data(data):
    with open('cars.json', 'w') as f:
        json.dump(data, f)

##-----------------------------------------------------------------------------------------------------------------------------



##------------------------------------------Fast API --CREATED END POINTS------------------------------------------------------

#end1(TYPE=GET(retrieve))
@app.get('/')
def hello():
    return {'message': 'Car Service Management System FASTAPI'}


#end2(about, TYPE=GET(retrieve))
@app.get('/about')
def about():
    return {'message': 'A fully functional API to manage your car service records'}


#end3(showing data, TYPE=GET(retrieve))
@app.get('/view')
def view():
    data = load_data()
    return data


#end4(fetch particular car data, TYPE=GET(retrieve))
@app.get('/car/{car_id}')
def view_car(car_id: str = Path(..., description='ID of the car in the DB', examples='C001')):

    # load all cars
    data = load_data()

    if car_id in data:
        return data[car_id]

    raise HTTPException(status_code=404, detail='Car not found')


#end5(Use Of Query To Fetch Cars, TYPE=GET(retrieve))
@app.get('/sort')
def sort_cars(
    sort_by: str = Query(..., description='Sort on the basis of kilometers_driven, service_charge or total_cost'),
    order: str = Query('asc', description='sort in asc or desc order')
):

    valid_fields = ['kilometers_driven', 'service_charge', 'total_cost']

    if sort_by not in valid_fields:
        raise HTTPException(status_code=400, detail=f'Invalid field select from {valid_fields}')

    if order not in ['asc', 'desc']:
        raise HTTPException(status_code=400, detail='Invalid order select between asc and desc')

    data = load_data()

    sort_order = True if order == 'desc' else False

    sorted_data = sorted(
        data.values(),
        key=lambda x: x.get(sort_by, 0),
        reverse=sort_order
    )

    return sorted_data


#end6(create car --> validate--> update in the server, TYPE=POST(Create))
@app.post('/create')
def create_car(car: car_rule):

    #1.load current data
    data = load_data()

    #2.check if entered id already exists or not
    if car.id in data:
        raise HTTPException(status_code=400, detail='Car already exists')

    #3. if it is new then add to data
    data[car.id] = car.model_dump(exclude=['id'])

    #4. save data
    save_data(data)

    return JSONResponse(status_code=201, content={"message": "Car created successfully"})


##end7  --> To Update Car Data, TYPE=PUT(update)

@app.put('/edit/{car_id}')
def update_car(car_id: str, car_update: car_update_rule):

    #STEP 2 → Load Already Existing Database
    data = load_data()

    #STEP 3 → Check Record Exists or Not
    if car_id not in data:
        raise HTTPException(status_code=404, detail='Car Not Found')

    #STEP 4 → Get Old Car Data
    existing_car_info = data[car_id]

    #STEP 5 → Get ONLY Fields That We Want To Update
    update_car_info = car_update.model_dump(exclude_unset=True)

    #STEP 6 → Merge Old + New Data
    for key, value in update_car_info.items():
        existing_car_info[key] = value

    #STEP 7 → Revalidate Entire Record
    existing_car_info['id'] = car_id
    car_pydantic_obj = car_rule(**existing_car_info)

    #STEP 8 → Convert Back to Dictionary
    existing_car_info = car_pydantic_obj.model_dump(exclude='id')

    #STEP 9 → Replace Old Record
    data[car_id] = existing_car_info

    #STEP 10 → Save Into JSON File
    save_data(data)

    #STEP 11 → Return Success Response
    return JSONResponse(status_code=200, content={'message': 'Updated Successfully'})




##end8  --> To Delete Car Data, TYPE=DELETE
@app.delete('/delete/{car_id}')
def delete_car(car_id: str):

    data = load_data()

    if car_id not in data:
        raise HTTPException(status_code=404, detail='Car Not Found')

    del data[car_id]

    save_data(data)

    return JSONResponse(content='Delete Car Successfully', status_code=200)