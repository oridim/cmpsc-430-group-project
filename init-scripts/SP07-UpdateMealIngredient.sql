create or replace procedure updateMealIngredient(
  pmealID          in number,
  pingredientID    in number,
  pamount          in number
) as
begin

    update Recipe
    set         mealID              =    pmealID,              
                ingredientID        =    pingredientID         ,     
                amount              =    pamount                
    where mealID = pmealID and ingredientID = pingredientID;
end;
/