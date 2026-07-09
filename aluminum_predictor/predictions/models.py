from django.db import models

class Prediction(models.Model):
    raw_material = models.FloatField()
    predicted_yield = models.FloatField()
    predicted_wastage = models.FloatField()
    predicted_recycle = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Prediction for {self.raw_material} Kg"

class Wastage(models.Model):
    prediction = models.ForeignKey(Prediction, related_name='wastages', on_delete=models.CASCADE)
    name = models.CharField(max_length=100)  
    amount = models.FloatField()  

    def __str__(self):
        return f"{self.name} ({self.amount} Kg)"

class Product(models.Model):
    prediction = models.ForeignKey(Prediction, related_name='products', on_delete=models.CASCADE)
    name = models.CharField(max_length=100)  
    description = models.TextField()  
    


    def __str__(self):
        return f"Product: {self.name}"
