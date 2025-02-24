from CommandDesk.models import Businesse, Customer


class Factory:
	"""
	Defines Objects that will be used in tets
	"""
	self.user = User.objects.create_user(username='testuser', password='testpassword')
    self.business = Businesse.objects.create(
            name='Test Business',
            unique_id='123456',
            owner=self.user,
            category='retail'
        ) 