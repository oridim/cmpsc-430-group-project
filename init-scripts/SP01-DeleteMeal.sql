create or replace procedure DeleteMeal (

    pID in number

) as
begin

delete from Meal
where id = pID;

end;
/