var mix = {
    methods: {
        signUp () {
            const name = document.querySelector('#name').value
            const username = document.querySelector('#login').value
            const email = document.querySelector('#email').value
            const phone = document.querySelector('#phone').value
            const password = document.querySelector('#password').value
            
            // Проверяем, что все поля заполнены
            if (!name || !username || !email || !phone || !password) {
                alert('Пожалуйста, заполните все поля')
                return
            }
            
            this.postData('/api/sign-up/', JSON.stringify({ 
                name: name, 
                username: username,
                email: email,
                phone: phone,
                password: password 
            }))
                .then(({ data, status }) => {
                    location.assign(`/`)
                })
        }
    },
    mounted() {
    },
    data() {
        return {}
    }
}
