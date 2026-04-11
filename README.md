# distributed_image_processor

upload image
image goes to backend
then it is queued in the redis
then, it is taken from the queue
then worker start to process it
the status in the queue is changed to done
backend gives a response of the id for the processed image
it is shown back in the frontend.