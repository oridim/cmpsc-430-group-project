create or replace procedure removeMealIngredient (
    pmealID in number,
    pingredientID in number

) as
begin

delete from Recipe
where mealID = pmealID and ingredientID = pingredientID;

end;
/