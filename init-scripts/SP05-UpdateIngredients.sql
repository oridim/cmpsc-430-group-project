create or replace procedure deleteIngredient(
    pID in number,
    pname              in varchar2,
    pglutenfree        in number,
    pvegan             in number,
    pcarbohydratesgram in number,
    plipidsgram        in number,
    pproteinsgram      in number,
    pmeasurementunit   in varchar2
) as
begin

    update Ingredient
    set         pname               =    name,              
                pglutenfree         =    glutenFree,     
                pvegan              =    vegan,         
                pcarbohydratesgram  =    carbohydratesGram,
                plipidsgram         =    lipidsGram         ,
                pproteinsgram       =    proteinsGram     ,
                pmeasurementunit    =    measurementUnit  
    where id = pID;
end;
/