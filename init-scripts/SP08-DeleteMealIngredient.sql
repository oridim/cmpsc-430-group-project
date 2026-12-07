create or replace procedure removeMealIngredient (
    pmealID in number,
    pingredientID in number

) as
begin

delete from Reciple
where mealID = pmealID and ingredientID = pingredientID;

end;
/